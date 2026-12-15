# Honor/Huawei CD28 Router UI Reference

Router: Honor CD28V2 (Huawei, ChinaNet), firmware 10.0.2.1(C111), EMUI Router 9.0.2.3.
Login: http://192.168.101.1, admin password from router sticker.

## Top navigation

| Chinese | English |
|---------|---------|
| 主页 | Home |
| 我要上网 | Internet |
| 我的 Wi-Fi | My Wi-Fi |
| 终端管理 | Terminal Management |
| 更多功能 | More Functions |

## Wi-Fi Advanced settings

| Setting | Current | Recommended |
|---------|---------|-------------|
| 2.4G 信道 (channel) | 自适应 (1) adaptive | Fixed 1, 6, or 11 |
| 2.4G 模式 (mode) | 802.11b/g/n | 802.11g/n if available |
| 频宽设置 (bandwidth) | 40 MHz | 40 MHz OK |
| WMM | 开启 (on) | Keep on |

## Terminal Management toggles

| Element ID | Meaning | ic-bt_on | ic-bt_off |
|------------|---------|----------|-----------|
| ...__addblackbtn | Internet allow | Allowed | Blocked |
| ...__qosoff | QoS | Enabled | Disabled |
| dbhoOn_btnId | Dual-band preferred | On | Off |
| wifiOn2G_btnId | 2.4G WiFi | On | Off |

Legion5: MAC 14:F6:D8:18:12:B2, IP 192.168.101.194, Host_17, toggle Host_17__qosoff.

## Automation notes

Ember UI re-renders DOM between calls; element IDs shift. Coordinate clicks fragile.
Prefer manual UI navigation or authenticated fetch() from browser session.
JSON API at /api/... returns empty without auth cookie.