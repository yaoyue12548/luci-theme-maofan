import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {test} from 'node:test';

const root = new URL('../', import.meta.url);
const read = file => fs.readFileSync(new URL(file, root), 'utf8');
const collector = read('packages/maofan-data/root/usr/share/maofan/collector.uc');
const dashboard = read('packages/luci-app-maofan/htdocs/luci-static/resources/maofan/dashboard.js');

test('Baidu probe uses WAN-bound IPv4 and survives gateway changes and loss', () => {
  let fn = collector.slice(collector.indexOf('function probe_all_gateways('), collector.indexOf('// 7-day per-device'));
  fn = fn.replace('for (let w in (wan_info?.wans ?? []))', 'for (let w of (wan_info?.wans ?? []))')
    .replace('for (let k in keys(wan_latencies))', 'for (let k of keys(wan_latencies))');
  let response = '64 bytes: time=21.837 ms', command, calls = 0;
  const ctx = {
    PING_INTERVAL: 15, LATENCY_TARGET: 'www.baidu.com', wan_latencies: {},
    gateway_latency_ms: null, gateway_latency_ip: null,
    run_command: cmd => {command = cmd; calls++; return response;},
    match: (s, re) => s.match(re), type: v => typeof v, int: Math.trunc, keys: Object.keys
  };
  vm.runInNewContext(fn, ctx);
  const w = {name:'wan', up:true, gateway:'10.0.0.1', device:'ccmni2'};
  const info = {wans:[w], primary:w};
  ctx.probe_all_gateways(0, info);
  assert.equal(command, '/bin/ping -4 -c 1 -W 2 -I ccmni2 www.baidu.com 2>/dev/null');
  assert.equal(ctx.gateway_latency_ms, 21.8);
  assert.equal(ctx.wan_latencies.wan.target, 'www.baidu.com');
  response = '';
  for (const mono of [15, 30, 45]) ctx.probe_all_gateways(mono, info);
  assert.equal(ctx.gateway_latency_ms, null);
  assert.equal(ctx.wan_latencies.wan.status, 'timeout');
  const previous = calls;
  ctx.probe_all_gateways(60, info);
  assert.equal(calls, previous);
  response = '64 bytes: time=18.0 ms';
  w.gateway = null;
  ctx.probe_all_gateways(61, info);
  assert.equal(calls, previous + 1);
  assert.equal(ctx.gateway_latency_ms, 18);
  w.up = false;
  ctx.probe_all_gateways(70, info);
  assert.equal(ctx.wan_latencies.wan.status, 'offline');
  ctx.probe_all_gateways(80, {wans:[]});
  assert.equal(Object.keys(ctx.wan_latencies).length, 0);
});

test('latency UI names its target and displays success, pending, timeout and offline', () => {
  assert.ok(dashboard.includes("el('span', 'mf-row-label', '百度延迟')"));
  const renderer = dashboard.slice(dashboard.indexOf('\t\tvar lat = activeWan'), dashboard.indexOf('\t\tvar dnsList ='));
  for (const [activeWan, wanUp, expected] of [
    [{gateway_latency_ms:21.8, gateway_latency_status:'ok'}, true, '22 ms'],
    [{gateway_latency_status:'pending'}, true, '检测中'],
    [{gateway_latency_status:'timeout'}, true, '超时'],
    [{gateway_latency_status:'offline'}, false, '—']
  ]) {
    const ctx = {activeWan, wanUp, ui:{gwLatPill:{}}, setText:(el,text)=>{el.textContent=text;}};
    vm.runInNewContext(renderer,ctx);
    assert.equal(ctx.ui.gwLatPill.textContent,expected);
    if (activeWan.gateway_latency_ms != null) assert.ok(ctx.ui.gwLatPill.title.includes('www.baidu.com'));
  }
});
