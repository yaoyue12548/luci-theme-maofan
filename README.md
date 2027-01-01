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



## 自动发布

主分支三个软件包的源码、打包脚本或发布工作流变动时，GitHub Actions 在同一个任务内测试、制作两种格式并发布。版本后缀取工作流运行编号。无定时任务，单独修改文档不会触发发布。仅发布本仓库的更新，无上游定时同步。

保留上游 Apache-2.0 许可证与 NOTICE。蜂窝卡片和构建流程由本分支修改。
