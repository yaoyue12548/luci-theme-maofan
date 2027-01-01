#!/usr/bin/env python3
"""Build architecture-independent opkg packages without an SDK. Build native APK v3 packages with apk-tools."""
from pathlib import Path
import io
import tarfile
import time, os, subprocess, tempfile, re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist'
OUT.mkdir(exist_ok=True)
base = re.search(r'^PKG_VERSION:=(.+)$', (ROOT / 'packages/luci-app-maofan/Makefile').read_text(), re.M)[1]
VERSION = base + '-r' + str(int(os.environ.get('GITHUB_RUN_NUMBER', '1')))
APK = os.environ.get('APK', 'apk')
BUILD_MTIME = int(time.time())

DEPS = {
	'maofan-data': 'ucode, ucode-mod-fs, ucode-mod-ubus, ucode-mod-uci, ucode-mod-socket, curl, rpcd',
	'luci-app-maofan': 'luci-base, maofan-data',
	'luci-theme-maofan': 'luci-base',
}

DESCRIPTIONS = {
	'maofan-data': 'MaoFan OpenWrt telemetry collector, STUN NAT probe and static IP backend',
	'luci-app-maofan': 'MaoFan OpenWrt modern home network dashboard for LuCI',
	'luci-theme-maofan': 'MaoFan modern minimalist LuCI theme for OpenWrt 23.05 / 24.10 / 25.12+',
}


def archive(items):
	b = io.BytesIO()
	with tarfile.open(fileobj=b, mode='w:gz', format=tarfile.USTAR_FORMAT) as t:
		directories = set()
		for name, _, _ in items:
			parent = Path(name).parent
			while str(parent) not in ('.', '/'):
				directories.add(str(parent))
				parent = parent.parent
		for directory in sorted(directories, key=lambda p: (len(Path(p).parts), p)):
			info = tarfile.TarInfo('./' + directory)
			info.type = tarfile.DIRTYPE
			info.mode = 0o755
			info.uid = info.gid = 0
			info.mtime = BUILD_MTIME
			t.addfile(info)
		for name, data, mode in items:
			info = tarfile.TarInfo(name)
			info.size = len(data)
			info.mode = mode
			info.uid = info.gid = 0
			info.mtime = BUILD_MTIME
			t.addfile(info, io.BytesIO(data))
	return b.getvalue()


def is_executable(path):
	return (
		'/rpcd/maofan' in path
		or '/libexec/maofan-run' in path
		or 'uci-defaults/' in path
		or 'etc/init.d/' in path
	)


for pkg, deps in DEPS.items():
	src = ROOT / 'packages' / pkg
	files = []
	for folder, prefix in [('root', ''), ('htdocs', 'www/'), ('ucode/template', 'usr/share/ucode/luci/template/')]:
		base = src / folder
		if not base.exists():
			continue
		for f in sorted(base.rglob('*')):
			if not f.is_file():
				continue
			rel = f.relative_to(base)
			if any(part.startswith('.') for part in rel.parts):
				continue
			path = prefix + rel.as_posix()
			mode = 0o755 if is_executable(path) else 0o644
			files.append(('./' + path, f.read_bytes(), mode))

	control = (
		f'Package: {pkg}\n'
		f'Version: {VERSION}\n'
		f'Architecture: all\n'
		f'Depends: {deps}\n'
		f'Section: luci\n'
		f'License: Apache-2.0\n'
		f'Description: {DESCRIPTIONS.get(pkg, "MaoFan OpenWrt package")}\n'
		f'Installed-Size: {sum(len(x[1]) for x in files)}\n'
	)

	post = '#!/bin/sh\n[ -n "${IPKG_INSTROOT:-}" ] && exit 0\n'
	if pkg == 'luci-theme-maofan':
		post += '/etc/uci-defaults/30-luci-theme-maofan\n'
	post += 'rm -rf /tmp/luci-indexcache* /tmp/luci-modulecache\n'
	post += '[ -f /usr/lib/opkg/status ] && touch /usr/lib/opkg/status 2>/dev/null || true\n'
	post += '[ -f /lib/apk/db/installed ] && touch /lib/apk/db/installed 2>/dev/null || true\n'
	post += '/etc/init.d/rpcd reload >/dev/null 2>&1 || true\n'
	if pkg == 'maofan-data':
		post += '/etc/init.d/maofan-collector enable >/dev/null 2>&1 || true\n'
		post += '/etc/init.d/maofan-collector restart >/dev/null 2>&1 || true\n'
	post += 'exit 0\n'

	controls = [
		('./control', control.encode(), 0o644),
		('./postinst', post.encode(), 0o755),
	]

	if pkg == 'maofan-data':
		controls.append(('./conffiles', b'/etc/config/maofan\n', 0o644))
		prerm = (
			'#!/bin/sh\n'
			'[ -n "${IPKG_INSTROOT:-}" ] && exit 0\n'
			'/etc/init.d/maofan-collector stop >/dev/null 2>&1 || true\n'
			'[ "$1" = upgrade ] || /etc/init.d/maofan-collector disable >/dev/null 2>&1 || true\n'
			'[ "$1" = upgrade ] || rm -f /tmp/maofan-history.json /tmp/maofan-history.json.new\n'
			'exit 0\n'
		)
		controls.append(('./prerm', prerm.encode(), 0o755))

	if pkg == 'luci-theme-maofan':
		rm = (
			'#!/bin/sh\n'
			'[ -n "${IPKG_INSTROOT:-}" ] && exit 0\n'
			'[ "$1" = upgrade ] && exit 0\n'
			'uci -q delete luci.themes.Maofan\n'
			'if [ "$(uci -q get luci.main.mediaurlbase)" = /luci-static/maofan ]; then\n'
			'  if [ -d /www/luci-static/bootstrap ]; then uci set luci.main.mediaurlbase=/luci-static/bootstrap\n'
			'  elif [ -d /www/luci-static/argon ]; then uci set luci.main.mediaurlbase=/luci-static/argon; fi\n'
			'fi\n'
			'uci commit luci\n'
			'exit 0\n'
		)
		controls.append(('./postrm', rm.encode(), 0o755))

	result = archive([
		('./debian-binary', b'2.0\n', 0o644),
		('./control.tar.gz', archive(controls), 0o644),
		('./data.tar.gz', archive(files), 0o644),
	])
	path = OUT / f'{pkg}_{VERSION}_all.ipk'
	path.write_bytes(result)
	print(path.name, len(result))

	# Reuse the IPK payload and map its lifecycle hooks to APK v3.
	with tempfile.TemporaryDirectory() as tmp:
		root = Path(tmp) / 'root'
		for name, data, mode in files:
			file = root / name
			file.parent.mkdir(parents=True, exist_ok=True)
			file.write_bytes(data)
			file.chmod(mode)
		output = OUT / f'{pkg}-{VERSION}.apk'
		args = [APK, 'mkpkg', '--files', root, '--output', output]
		for key, val in dict(name=pkg, version=VERSION, arch='noarch', license='Apache-2.0',
		                     description=DESCRIPTIONS[pkg], depends=deps.replace(',', '')).items():
			args.extend(['--info', f'{key}:{val}'])
		hooks = {'./postinst': ['post-install', 'post-upgrade'], './prerm': ['pre-deinstall'], './postrm': ['post-deinstall']}
		for name, data, mode in controls:
			for event in hooks.get(name, []):
				file = Path(tmp) / event
				file.write_bytes(data)
				file.chmod(mode)
				args.extend(['--script', f'{event}:{file}'])
		subprocess.run(args, check=True)
		subprocess.run([APK, 'verify', '--allow-untrusted', output], check=True)
