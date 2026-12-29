# SQL 模板

建人群的模板都在真实账号上建成过。用的时候只替换三样：`B0XXXXXXXX`（产品编号）、`segment_name` 后面的英文人群名（从 `data/` 里原样复制）、搜索词。**其余不要改写。**

两类 SQL，跑的地方不一样：

| 类型 | 在哪里跑 | 返回什么 |
|---|---|---|
| 查人数 | AMC 查询编辑器（和普通报表一样） | 一张表，告诉你有多少人 |
| 建人群 | AMC 的 Audiences 页 | 不返回表，返回一个人群 |

时间窗口都在页面上选，不写进 SQL。

---

## 一、现成人群（亚马逊分好的 6000 多个）

🔴 用哪张表，看人群**英文名的前缀**，不看它属于哪个大类：

| 英文名前缀 | 建人群用的表 | 查人数用的表 |
|---|---|---|
| `IM -` 开头 | `audience_segments_amer_inmarket_for_audiences` | `audience_segments_amer_inmarket_snapshot_for_audiences` |
| `LS -` 开头 | `audience_segments_amer_lifestyle_for_audiences` | `audience_segments_amer_lifestyle_snapshot_for_audiences` |

「感兴趣」和「人生大事」两类里的人群，名字绝大多数是 `LS -` 开头，用生活方式那张表（咖啡爱好者、刚搬家都是这样建成的）。

少数名字不带这两个前缀的（Twitch、Amazon Fresh 相似人群等，几十个）：没有验证过能在 AMC 里建，只建议在 SD 里直接选。

表名里的 `amer` 是北美和南美。欧洲、亚太的实例表名不同，让用户在 AMC 左侧的表清单里搜 `audience_segments` 确认。

**A1. 建人群：一个现成人群**

```sql
/* yx-amazon-audience A1：一个现成人群 */
SELECT DISTINCT user_id
FROM audience_segments_amer_lifestyle_for_audiences
WHERE user_id IS NOT NULL
  AND segment_name = 'LS - Dog Owners (Pets Profile Users)'
```

名字是 `IM -` 开头的人群，把表名换成 `audience_segments_amer_inmarket_for_audiences`。

**A2. 查人数：几个现成人群各有多少人**

```sql
/* yx-amazon-audience A2：现成人群各有多少人 */
SELECT segment_name AS segment,
       COUNT(DISTINCT user_id) AS users
FROM audience_segments_amer_lifestyle_snapshot_for_audiences
WHERE segment_name IN ('LS - Dog Owners (Pets Profile Users)', 'LS - New Parent')
GROUP BY 1
```

---

## 二、自家行为人群（看过、加购过、买过你的产品）

来自 `conversions_for_audiences`。只包含**近期被你的广告触达过**的人的行为，没看过你广告的人不在里面。

`event_subtype` 常用取值：`detailPageView` 看过详情页、`shoppingCart` 加购、`order` 下单、`saveForLater` 稍后再买、`wishList` 心愿单、`babyRegistry` 婴儿清单。

🔴 产品编号一律写 `COALESCE(tracked_asin, tracked_item)`。加购、看详情这些记录的 `tracked_asin` 是空的，编号在 `tracked_item`；只有订单两列都有。

**B1. 加购没买**

```sql
/* yx-amazon-audience B1：加购了指定产品、没买 */
SELECT user_id
FROM conversions_for_audiences
WHERE user_id IS NOT NULL
  AND COALESCE(tracked_asin, tracked_item) IN ('B0XXXXXXXX')
GROUP BY user_id
HAVING SUM(CASE WHEN event_subtype = 'shoppingCart' THEN 1 ELSE 0 END) > 0
   AND SUM(CASE WHEN event_subtype = 'order' THEN 1 ELSE 0 END) = 0
```

**B2. 看过详情页，没加购也没买**

```sql
/* yx-amazon-audience B2：看过详情页、没加购、没买 */
SELECT user_id
FROM conversions_for_audiences
WHERE user_id IS NOT NULL
  AND COALESCE(tracked_asin, tracked_item) IN ('B0XXXXXXXX')
GROUP BY user_id
HAVING SUM(CASE WHEN event_subtype = 'detailPageView' THEN 1 ELSE 0 END) > 0
   AND SUM(CASE WHEN event_subtype IN ('order', 'shoppingCart') THEN 1 ELSE 0 END) = 0
```

**B3. 放进稍后再买或心愿单，没买**

```sql
/* yx-amazon-audience B3：稍后再买或心愿单、没买 */
SELECT user_id
FROM conversions_for_audiences
WHERE user_id IS NOT NULL
  AND COALESCE(tracked_asin, tracked_item) IN ('B0XXXXXXXX')
GROUP BY user_id
HAVING SUM(CASE WHEN event_subtype IN ('saveForLater', 'wishList') THEN 1 ELSE 0 END) > 0
   AND SUM(CASE WHEN event_subtype = 'order' THEN 1 ELSE 0 END) = 0
```

**B4. 加进婴儿清单**

```sql
/* yx-amazon-audience B4：把指定产品加进婴儿清单的人 */
SELECT user_id
FROM conversions_for_audiences
WHERE user_id IS NOT NULL
  AND COALESCE(tracked_asin, tracked_item) IN ('B0XXXXXXXX')
  AND event_subtype = 'babyRegistry'
GROUP BY user_id
```

**B5. 买过指定产品（老客）**

```sql
/* yx-amazon-audience B5：买过指定产品的人 */
SELECT DISTINCT user_id
FROM conversions_for_audiences
WHERE user_id IS NOT NULL
  AND event_subtype = 'order'
  AND tracked_asin IN ('B0XXXXXXXX')
```

**B6. 买了 A，没买 B（交叉销售）**

```sql
/* yx-amazon-audience B6：买了 A 没买 B，A 写第一个编号，B 写第二个 */
SELECT user_id
FROM conversions_for_audiences
WHERE user_id IS NOT NULL
  AND event_subtype = 'order'
  AND tracked_asin IN ('B0AAAAAAAA', 'B0BBBBBBBB')
GROUP BY user_id
HAVING SUM(CASE WHEN tracked_asin = 'B0AAAAAAAA' THEN 1 ELSE 0 END) > 0
   AND SUM(CASE WHEN tracked_asin = 'B0BBBBBBBB' THEN 1 ELSE 0 END) = 0
```

**B7. 买过一阵子了，该回购了（耗材）**

窗口选长一点（比如近 90 天），日期写成「今天往前推一个消耗周期」的那一天。你替用户算好日期再给他。

```sql
/* yx-amazon-audience B7：买过指定产品，并且最后一次购买早于某一天 */
SELECT user_id
FROM conversions_for_audiences
WHERE user_id IS NOT NULL
  AND event_subtype = 'order'
  AND tracked_asin IN ('B0XXXXXXXX')
GROUP BY user_id
HAVING MAX(event_date_utc) < CAST('2026-01-01' AS DATE)
```

**B8. 点过这个产品的广告，没买**

```sql
/* yx-amazon-audience B8：点过指定产品的广告、没买 */
SELECT s.user_id
FROM (SELECT DISTINCT user_id
      FROM sponsored_ads_traffic_for_audiences
      WHERE user_id IS NOT NULL AND clicks > 0 AND creative_asin IN ('B0XXXXXXXX')) s
LEFT JOIN (SELECT DISTINCT user_id
           FROM conversions_for_audiences
           WHERE event_subtype = 'order' AND tracked_asin IN ('B0XXXXXXXX')) o
  ON s.user_id = o.user_id
WHERE o.user_id IS NULL
```

**B9. 搜过某个词、看到过你的广告、没点**

```sql
/* yx-amazon-audience B9：搜过指定词、看到广告、没点 */
SELECT user_id
FROM sponsored_ads_traffic_for_audiences
WHERE user_id IS NOT NULL
  AND LOWER(customer_search_term) = 'your keyword here'
GROUP BY user_id
HAVING SUM(impressions) > 0 AND SUM(clicks) = 0
```

**B10. 逛过品牌旗舰店，没买**

```sql
/* yx-amazon-audience B10：逛过旗舰店、没买 */
SELECT s.user_id
FROM (SELECT DISTINCT user_id
      FROM amazon_brand_store_page_views_for_audiences
      WHERE user_id IS NOT NULL) s
LEFT JOIN (SELECT DISTINCT user_id
           FROM conversions_for_audiences
           WHERE event_subtype = 'order') o
  ON s.user_id = o.user_id
WHERE o.user_id IS NULL
```

**B11. 买过两次以上（忠实老客）**

```sql
/* yx-amazon-audience B11：买过两次以上的人 */
SELECT user_id
FROM amazon_retail_purchases_for_audiences
WHERE user_id IS NOT NULL
GROUP BY user_id
HAVING COUNT(DISTINCT purchase_id) >= 2
```

**B12. 去年旺季买过的人**

SQL 不带条件，靠窗口圈人：窗口选去年旺季那一段（比如去年 11 月 1 日到今年 1 月 1 日）。

```sql
/* yx-amazon-audience B12：窗口期内买过的人，窗口选去年旺季 */
SELECT DISTINCT user_id
FROM amazon_retail_purchases_for_audiences
WHERE user_id IS NOT NULL
```

`amazon_retail_purchases_for_audiences` 里还有两个有用的标记：`is_gift_flag = TRUE`（当礼物买的）、`is_business_flag = TRUE`（企业买家）。这两种人通常很少，单个产品圈不够数，要全店、窗口拉到一年以上才建得成。

---

## 三、车库人群（汽配）

`amazon_your_garage_all_for_audiences`：买家在亚马逊「我的车库」里存过的车。字段有品牌 `garage_make`、车型 `garage_model`、年份 `garage_year`，另有车身、发动机、驱动方式。

🔴 存过这款车 ≠ 现在开这款车。方案里向用户说明。

**C1. 建人群：某个车型，卡年份**

```sql
/* yx-amazon-audience C1：存过指定车型的人，可卡年份 */
SELECT DISTINCT user_id
FROM amazon_your_garage_all_for_audiences
WHERE user_id IS NOT NULL
  AND marketplace_name = 'AMAZON.COM'
  AND UPPER(garage_make) = 'FORD'
  AND UPPER(garage_model) = 'F-150'
  AND garage_year BETWEEN 2015 AND 2020
```

只按品牌圈：去掉车型和年份两行。不卡年份：去掉最后一行。

**C2. 查人数：某个车型各年份多少人**

```sql
/* yx-amazon-audience C2：指定车型各年份的人数 */
SELECT garage_year AS model_year,
       COUNT(DISTINCT user_id) AS users
FROM amazon_your_garage_all_for_audiences
WHERE user_id IS NOT NULL
  AND marketplace_name = 'AMAZON.COM'
  AND UPPER(garage_model) = 'F-150'
GROUP BY 1
```

---

## 四、组合（几层叠在一起）

写法固定：每一层先各自 `SELECT DISTINCT user_id`，再用 `JOIN ... ON a.user_id = b.user_id` 叠起来。要几层就 JOIN 几次。

下面说的「看过没买」，和 B2 是同一群人：看过详情页、没加购、也没下单。加购了没买的人用 B1，不要混在一起。

**D1. 两个现成人群叠加**（例：刚搬家 ＋ 养狗）

```sql
/* yx-amazon-audience D1：两个现成人群都符合的人 */
SELECT a.user_id
FROM (SELECT DISTINCT user_id
      FROM audience_segments_amer_lifestyle_for_audiences
      WHERE user_id IS NOT NULL AND segment_name = 'LS - Recent Movers (3 Months)') a
JOIN (SELECT DISTINCT user_id
      FROM audience_segments_amer_lifestyle_for_audiences
      WHERE user_id IS NOT NULL AND segment_name = 'LS - Dog Owners (Pets Profile Users)') b
  ON a.user_id = b.user_id
```

**D2. 现成人群 ＋ 自家行为**（例：新手父母 ＋ 看过主推款没买）

```sql
/* yx-amazon-audience D2：现成人群里，看过指定产品、没加购、没买的人 */
SELECT a.user_id
FROM (SELECT user_id
      FROM conversions_for_audiences
      WHERE user_id IS NOT NULL
        AND COALESCE(tracked_asin, tracked_item) IN ('B0XXXXXXXX')
      GROUP BY user_id
      HAVING SUM(CASE WHEN event_subtype = 'detailPageView' THEN 1 ELSE 0 END) > 0
         AND SUM(CASE WHEN event_subtype IN ('order', 'shoppingCart') THEN 1 ELSE 0 END) = 0) a
JOIN (SELECT DISTINCT user_id
      FROM audience_segments_amer_lifestyle_for_audiences
      WHERE user_id IS NOT NULL AND segment_name = 'LS - New Parent') b
  ON a.user_id = b.user_id
```

想圈全店而不是某个产品：去掉 `AND COALESCE(...) IN (...)` 那一行。

**D3. 三层叠加**（例：看过没买 ＋ 刚搬家 ＋ 养狗）

```sql
/* yx-amazon-audience D3：三层都符合的人 */
SELECT a.user_id
FROM (SELECT user_id
      FROM conversions_for_audiences
      WHERE user_id IS NOT NULL
      GROUP BY user_id
      HAVING SUM(CASE WHEN event_subtype = 'detailPageView' THEN 1 ELSE 0 END) > 0
         AND SUM(CASE WHEN event_subtype IN ('order', 'shoppingCart') THEN 1 ELSE 0 END) = 0) a
JOIN (SELECT DISTINCT user_id
      FROM audience_segments_amer_lifestyle_for_audiences
      WHERE user_id IS NOT NULL AND segment_name = 'LS - Recent Movers (3 Months)') b
  ON a.user_id = b.user_id
JOIN (SELECT DISTINCT user_id
      FROM audience_segments_amer_lifestyle_for_audiences
      WHERE user_id IS NOT NULL AND segment_name = 'LS - Dog Owners (Pets Profile Users)') c
  ON a.user_id = c.user_id
```

**D4. 车库 ＋ 现成人群**（例：存过 F-150 ＋ 养狗）

把 D1 里的 `a` 换成 C1 的那段即可。

**D5. 查人数：一层一层叠下来各剩多少人**

建之前先跑这个，看叠到第几层就不够 2000 了。

```sql
/* yx-amazon-audience D5：自家行为 x 两个现成人群，各种组合的人数 */
WITH s AS (
  SELECT user_id,
         MAX(CASE WHEN segment_name = 'LS - Recent Movers (3 Months)' THEN 1 ELSE 0 END) AS seg1,
         MAX(CASE WHEN segment_name = 'LS - Dog Owners (Pets Profile Users)' THEN 1 ELSE 0 END) AS seg2
  FROM audience_segments_amer_lifestyle_snapshot_for_audiences
  WHERE segment_name IN ('LS - Recent Movers (3 Months)', 'LS - Dog Owners (Pets Profile Users)')
  GROUP BY 1
),
v AS (
  SELECT user_id
  FROM conversions_for_audiences
  WHERE user_id IS NOT NULL
  GROUP BY 1
  HAVING SUM(CASE WHEN event_subtype = 'detailPageView' THEN 1 ELSE 0 END) > 0
     AND SUM(CASE WHEN event_subtype IN ('order', 'shoppingCart') THEN 1 ELSE 0 END) = 0
)
SELECT '1_看过没买' AS layer, COUNT(DISTINCT v.user_id) AS users FROM v
UNION ALL
SELECT '2_加上人群1' AS layer, COUNT(DISTINCT v.user_id) AS users
FROM v JOIN s ON v.user_id = s.user_id WHERE s.seg1 = 1
UNION ALL
SELECT '3_再加上人群2' AS layer, COUNT(DISTINCT v.user_id) AS users
FROM v JOIN s ON v.user_id = s.user_id WHERE s.seg1 = 1 AND s.seg2 = 1
```

---

## 五、转化时长

见 `03-转化时长.md`。

---

## 改写时的硬规矩

- 建人群的 SQL 最终只能输出 `user_id` 一列。
- 注释只用 `/* */`，不用 `--`。
- `segment_name` 必须和 `data/` 里的英文原名一字不差，包括空格、括号、连字符。
- 不要在 SQL 里写日期范围来代替窗口（B7 那种「早于某一天」的条件除外）。
- 用户要的组合模板里没有：按「每层各自 DISTINCT，再 JOIN」的写法拼，拼完先让他跑查人数。
