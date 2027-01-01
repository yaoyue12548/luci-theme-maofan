'use strict';
import { is_public4, parse_public_ipv4 } from '../packages/maofan-data/root/usr/share/maofan/public-ip.uc';

function check(actual, expected, label) {
	if (actual != expected) die(label + ': ' + actual + ' != ' + expected);
}

check(parse_public_ipv4(' 8.8.8.8\n'), '8.8.8.8', 'plain IPv4');
check(parse_public_ipv4('当前 IP：1.1.1.1  来自于：中国'), '1.1.1.1', 'IPIP response');
for (let ip in ['0.0.0.0', '10.0.0.1', '100.64.0.1', '127.0.0.1', '169.254.1.1',
	'172.16.0.1', '192.168.1.1', '192.0.2.1', '198.18.0.1', '198.51.100.1',
	'203.0.113.1', '224.0.0.1', '255.255.255.255', '256.1.1.1']) {
	check(is_public4(ip), false, 'reserved or invalid IPv4 ' + ip);
	check(parse_public_ipv4(ip), null, 'reject reserved response ' + ip);
}
for (let bad in [null, '', '::1', '<html>Error 8.8.8.8</html>', '8.8.8.8.example.com', 'not an IP'])
	check(parse_public_ipv4(bad), null, 'reject malformed response');
print('PASS public IPv4 fallback parser\n');
