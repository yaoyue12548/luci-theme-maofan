# MaoFan 蜂窝版

基于 [huladabang/luci-theme-maofan](https://github.com/huladabang/luci-theme-maofan) 的 OpenWrt LuCI 主题和仪表盘。保留顶部速率和上网信息，用蜂窝数据替换实时流量图。卡片显示运营商、注册类型、聚合频段、签约速率、QCI、RSRP、SINR、RSRQ、RSSI 和已用流量。

## 下载与安装

从 [Releases](https://github.com/yaoyue12548/luci-theme-maofan/releases/latest) 下载同一版本、同一格式的三个包，并核对 SHA256SUMS.txt。

| 固件 | 格式 |
| --- | --- |
| OpenWrt 23.05、24.10 等使用 opkg 的 ucode LuCI 固件 | IPK |
| OpenWrt 25.12 及之后使用 apk 的固件 | APK v3 |

通过软件包管理器依次安装 maofan-data、luci-app-maofan、luci-theme-maofan。在系统设置的语言与界面中选择 Maofan。APK 为未签名本地包，请先核对来源和散列值。旧版 Lua LuCI 不在支持范围内。

蜂窝功能需要固件提供 CModem 的 view.status.include.15_cmodem-cellular 组件。没有该组件时会显示提示。NAT 检测使用 ucode-mod-socket，已有 maofan-stun 的设备可继续使用它。

## 公网 IPv4 与延迟检测

公网 IPv4 优先使用独立的 `maofan-stun` 或 `ucode-mod-socket` 查询。如果固件中的 ucode 与 socket 模块版本不匹配，或 STUN 查询失败，会通过当前 WAN 网卡直连 HTTPS 地址查询服务（`myip.ipip.net`，备用 `ipv4.icanhazip.com`）。该方式只查询公网 IPv4，NAT 类型显示未知，后台每 5 分钟重试 STUN。安装包包含 `curl` 依赖；查询验证 TLS，限制超时和响应大小，并绕过代理环境变量。

“百度延迟”通过当前 WAN 网卡执行 IPv4 ping，目标为 `www.baidu.com`。正常每 15 秒探测一次，单次等待最多 2 秒，连续失败 3 次后改为每 60 秒重试。页面区分数值、检测中、超时和离线状态。默认网关仍单独显示；百度延迟表示到百度的往返时间。为兼容现有接口，延迟数值仍使用 `gateway_latency_ms`，新增的 `gateway_latency_target` 明确标记检测目标。

回归测试：`node --test tests/latency.test.mjs`；在具备 ucode 和 fs 模块的环境运行 `ucode tests/public-ip.test.uc`。

## 自动发布

主分支三个软件包的源码、打包脚本或发布工作流变动时，GitHub Actions 在同一个任务内测试、制作两种格式并发布。版本后缀取工作流运行编号。无定时任务，单独修改文档不会触发发布。仅发布本仓库的更新，无上游定时同步。

保留上游 Apache-2.0 许可证与 NOTICE。蜂窝卡片和构建流程由本分支修改。
