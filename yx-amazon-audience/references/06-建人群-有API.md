# 第六步：建人群（接了广告 API）

用户说接了 Ads API、并且能调 AMC 接口时走这条路。接口细节亚马逊会更新，动手前以官方文档为准；下面是实际建成过的写法。

## 建之前

🔴 把三样东西给用户看，他说「建」再提交：人群名、SQL、窗口。提交之后撤不回来。

🔴 先查同名人群是否已存在，存在就不重复建。

## 建规则人群

```
POST https://advertising-api.amazon.com/amc/audiences/query
```

请求头：`Amazon-Advertising-API-ClientId`、`Authorization: Bearer <token>`、`Amazon-Advertising-API-MarketplaceId`、`Amazon-Advertising-API-AdvertiserId`（AMC 实例对应的 entity id）、`Content-Type: application/json`。

请求体：

```json
{
  "instanceId": "<AMC 实例 ID>",
  "advertiserId": "<entity id>",
  "entityId": "<entity id>",
  "audienceName": "养狗且看过没买-狗窝-30天-0115",
  "query": "<SQL，一行>",
  "timeWindowStart": "2026-01-01T00:00:00",
  "timeWindowEnd": "2026-01-31T00:00:00",
  "timeWindowTimeZone": "America/Los_Angeles"
}
```

成功返回一个执行编号，状态是 PENDING。北美以外的站点换成对应区域的域名。

## 建相似人群

```
POST https://advertising-api.amazon.com/amc/audiences/lookalike
```

请求体在上面的基础上多一个 `lookalikeAudienceExpectedReach`，表示相似程度（越相似人越少）。允许的取值以接口返回的提示为准。`query` 写种子人群的 SQL。

## 查人数

查人数走普通的 AMC 查询接口（workflowExecutions），不是建人群的接口：提交 SQL 和窗口 → 轮询状态 → 成功后取下载链接读结果。

## 查建好没有

🔴 人群「完成」不等于「能用」。要以广告接口里能查到为准：

```
POST https://advertising-api.amazon.com/adsApi/v1/query/audiences
```

请求体里用 `adProductsFilter` 分别查 `SPONSORED_PRODUCTS` 和 `SPONSORED_BRANDS`，在返回的人群里按名字找。找到并且 `targetable` 为真，才算能挂到广告上。

从提交到能用，作者测下来快的二十分钟、慢的一个多小时。告诉用户这个时间，隔一阵查一次，不要密集轮询。

## 挂到活动上

能用之后，可以通过接口给活动设置受众竞价调整，也可以让用户自己在后台设。🔴 改活动出价是直接花钱的操作：改之前把「哪个活动、哪个人群、加多少」列给用户确认。

## 失败了

- 返回 4xx：把错误信息原样读给用户，多半是 SQL 写法或字段名问题，对照 `SQL模板.md`；
- 提交成功但后来变成失败：最常见是人数不到 2000，按 `05-组合方案.md` 放宽后重建；
- 同一个人群失败两次：停下来，把情况告诉用户，不要继续试。
