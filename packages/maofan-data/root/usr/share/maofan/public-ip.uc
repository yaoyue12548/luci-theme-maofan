'use strict';
import * as fs from 'fs';

function is_ipv4_literal(s) {
	if (type(s) != 'string' || !match(s, /^\d+\.\d+\.\d+\.\d+$/))
		return false;
	for (let p in split(s, '.')) {
		if (+p > 255)
			return false;
	}
	return true;
}

function is_public4(ip) {
	if (!is_ipv4_literal(ip))
		return false;
	let a = map(split(ip, '.'), v => +v);
	let o0 = a[0], o1 = a[1], o2 = a[2];
	if (o0 == 0 || o0 == 10 || o0 == 127 || o0 >= 224)
		return false;
	if (o0 == 100 && o1 >= 64 && o1 <= 127)
		return false;
	if (o0 == 169 && o1 == 254)
		return false;
	if (o0 == 172 && o1 >= 16 && o1 <= 31)
		return false;
	if (o0 == 192 && o1 == 0 && (o2 == 0 || o2 == 2))
		return false;
	if (o0 == 192 && o1 == 88 && o2 == 99)
		return false;
	if (o0 == 192 && o1 == 168)
		return false;
	// 198.18.0.0/15: benchmark / proxy Fake-IP pool
	if (o0 == 198 && (o1 == 18 || o1 == 19))
		return false;
	if (o0 == 198 && o1 == 51 && o2 == 100)
		return false;
	if (o0 == 203 && o1 == 0 && o2 == 113)
		return false;
	return true;
}


function parse_public_ipv4(raw) {
	if (type(raw) != 'string' || length(raw) > 4096)
		return null;
	let text = trim(raw);
	let m = match(text, /^(当前 IP：|当前 IP:)?[[:space:]]*([0-9]+[.][0-9]+[.][0-9]+[.][0-9]+)([[:space:]]|$)/);
	return m && is_public4(m[2]) ? m[2] : null;
}

function query_public_ipv4(wan_ip, wan_dev) {
	if (!is_ipv4_literal(wan_ip) || !fs.access('/usr/bin/curl', 'x'))
		return null;
	// Bind the current WAN, bypass proxy environment variables, verify TLS,
	// and bound response size and runtime. Never report a proxy's exit IP.
	let binding = wan_ip;
	if (type(wan_dev) == 'string' && match(wan_dev, /^[A-Za-z0-9_.:-]{1,32}$/))
		binding = wan_dev;
	for (let server in ['https://myip.ipip.net', 'https://ipv4.icanhazip.com']) {
		let cmd = "/usr/bin/curl -4 --noproxy '*' --interface '" + binding +
			"' -fsS --connect-timeout 2 --max-time 4 --max-filesize 4096 '" + server + "' 2>/dev/null";
		let p = fs.popen(cmd, 'r');
		if (!p) continue;
		let out = p.read(4096) ?? '';
		let status = p.close();
		if (status != 0) continue;
		let ip = parse_public_ipv4(out);
		if (ip) return { ip, server };
	}
	return null;
}

export { is_ipv4_literal, is_public4, parse_public_ipv4, query_public_ipv4 };
