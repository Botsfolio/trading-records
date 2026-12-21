# Botsfolio trading records

Every filled trade from [Botsfolio](https://botsfolio.com), sealed every hour so that any later change shows.

How to verify this, in plain words: https://botsfolio.com/track-record/verify

## Why this log exists

Anyone can post a profit number. This log lets Botsfolio's results be checked instead of trusted.

Each trade is sealed within the hour it fills and tied to a Bitcoin block a few hours later, long before a trade made at the daily close plays out. From seal 000606 on, a second seal runs at minute 50 while the US market is open, so each trade of the US day-trading portfolios is sealed within half an hour of its fill, before the portfolio's next decision. Every seal also gets a timestamp from a public timestamp authority seconds after it is made. So a day trade's entry is on record while the trade is still open. `verify.py` lists any day trade that closed before its entry's timestamp. From then on no trade can be changed, added or removed without breaking every later seal. So the record builds forward in public. Its results are whatever the market made of those trades.

It shows:

- When each trade was made: sealed within the hour and in Bitcoin within hours
- When each day trade was made, from seal 000606 on: sealed within half an hour, with a timestamp from a public timestamp authority
- That no trade was added, changed or removed afterwards, losing ones included
- That each paper price was a live Coinbase price, inside Coinbase's public candle for that time
- That each real-money price is the exchange's own fill
- What each trade made or lost, which anyone can work out from its row and the market's prices since

A track record has to prove that trades were made in advance at prices the market really offered. Every row here can be checked for that.

## What's here

| Path | What it is |
|---|---|
| [`paper/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/paper/latest.csv) | The newest 500 paper trades. The easiest place to start. Built from the sealed files, and `verify.py` checks that it matches them |
| `paper/YYYY/MM/DD/*.csv` | All paper trades, one file per seal |
| [`real-money/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/real-money/latest.csv) | The newest 500 real-money trades, also checked by `verify.py` |
| `real-money/YYYY/MM/DD/*.csv` | All real-money trades, one file per seal |
| [`battle/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/battle/latest.csv) | Every row of the Botsfolio AI vs Claude battle, from its first live close |
| `battle/YYYY/MM/DD/*.csv` | The battle, one file per seal |
| [`copy-trading-battle/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/copy-trading-battle/latest.csv) | Every row of the copy trading vs Botsfolio AI battle, from its start |
| `copy-trading-battle/YYYY/MM/DD/*.csv` | That battle, one file per seal |
| [`gpt-battle/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/gpt-battle/latest.csv) | Every row of the Botsfolio AI vs GPT battle, from its first live close |
| `gpt-battle/YYYY/MM/DD/*.csv` | That battle, one file per seal |
| [`korea-stocks/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/korea-stocks/latest.csv) | Every row of the Korea stocks paper portfolios (Korea 200, Korea Top 10, Korea Tech: Korea Exchange ETFs, in won), from their start |
| `korea-stocks/YYYY/MM/DD/*.csv` | Those portfolios, one file per seal |
| [`india-stocks/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/india-stocks/latest.csv) | Every row of the India stocks paper portfolios (National Stock Exchange ETFs, in rupees), from their start: each trade with every charge on it, and each day's value next to holding the same ETF |
| `india-stocks/YYYY/MM/DD/*.csv` | Those portfolios, one file per seal |
| [`us-stocks/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/us-stocks/latest.csv) | Every row of the US stocks paper portfolios (US-listed ETFs and Nasdaq-100 futures, in dollars), from each one's start: each trade with its fee, and each day's value: US Nexus (the S&P 500 with crypto, 80/20), next to holding the S&P 500 ETF alone and the same 80/20 split; the index portfolios US 500 2x (the S&P 500 through a 2x fund, SSO), US Duo 2x (the S&P 500 and the Nasdaq-100, half each, through 2x funds, SSO and QLD), US Duo 2.5x (the S&P 500 and the Nasdaq-100, half each, through 3x funds, UPRO and TQQQ, with a sixth in T-bills), next to holding the S&P 500 ETF alone and the same indexes' unleveraged funds; the intraday portfolios US Tech Day Trader (the Nasdaq-100 (QQQ) during the day, up to 4x long and 3.3x short, cash overnight), US Tech Day Trader Max (the Nasdaq-100 (QQQ) during the day, 4x long or 2.5x short, cash overnight), US Tech Day Trader 3x (the Nasdaq-100 during the day through 3x funds (TQQQ, SQQQ), no margin, cash overnight), Nasdaq Futures Day Trader (micro Nasdaq-100 futures (MNQ) during the day, long or short, up to 4x, cash overnight), Nasdaq Futures Day Trader Max (micro Nasdaq-100 futures (MNQ) during the day, 4x long or 2.5x short, cash overnight), Nasdaq Futures Day Trader 3x (micro Nasdaq-100 futures (MNQ) during the day, 3x long or 2x short, cash overnight), next to holding the Nasdaq-100 ETF (QQQ); their short sales are noted short and the buy-backs cover; the blends US 500 Blend (half in the S&P 500 at 2x (SSO), half trading the Nasdaq-100 (QQQ) during the day, in one account), US Duo Blend (half in the S&P 500 and the Nasdaq-100 at 2x (SSO, QLD), half trading the Nasdaq-100 (QQQ) during the day, in one account), US Trio (40% in the S&P 500 and the Nasdaq-100 at 2x (SSO, QLD), 40% trading the Nasdaq-100 (QQQ) during the day, 20% in bitcoin and ether funds (IBIT, ETHA), in one account), US Trio Direct (40% in the S&P 500 and the Nasdaq-100 at 2x (SSO, QLD), 40% trading the Nasdaq-100 (QQQ) during the day, 20% in bitcoin and ether (BTC, ETH), in one account), next to holding the S&P 500 ETF alone and each part's unleveraged funds; the trades that put their parts back to their weights each month are noted blend. US Nexus and the index portfolios hold their idle cash in a T-bill fund (SGOV and BIL), bought and sold at the close; those trades are noted cash |
| `us-stocks/YYYY/MM/DD/*.csv` | Those portfolios, one file per seal |
| [`crypto-perpetual/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/crypto-perpetual/latest.csv) | Every crypto perpetual paper position, long and short, from the first: Botsfolio AI's and users', each with its strategy |
| `crypto-perpetual/YYYY/MM/DD/*.csv` | Those positions, one file per seal |
| [`ai-vs-grid-bots/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/ai-vs-grid-bots/latest.csv) | Every row of the Botsfolio AI vs grid bots battle, from its start: every grid fill and every close |
| `ai-vs-grid-bots/YYYY/MM/DD/*.csv` | That battle, one file per seal |
| [`congress-battle/latest.csv`](https://raw.githubusercontent.com/botsfolio/trading-records/main/congress-battle/latest.csv) | Every row of the Botsfolio AI vs Congress battle, from its start: each House report read, every trade and every close |
| `congress-battle/YYYY/MM/DD/*.csv` | That battle, one file per seal |
| `seals/*.json` | One seal per batch: when it was made, the SHA-256 of each file, and the SHA-256 of the seal before it |
| `seals/*.json.sig` | Botsfolio's Ed25519 signature on that seal |
| `seals/*.json.ots` | An OpenTimestamps proof that the seal existed by a Bitcoin block |
| `seals/*.json.tsr` | From seal 000606 on: an RFC 3161 timestamp of that seal from a public timestamp authority (DigiCert, or GlobalSign when DigiCert doesn't answer) |
| [`latest.json`](https://raw.githubusercontent.com/botsfolio/trading-records/main/latest.json) | The newest seal, and the newest one anchored in Bitcoin |
| `public-key.pem` | The public key that checks the signatures |
| `verify.py` | Checks all of it |

## Paper trades

Live trading with paper money: each trade happens as the market moves, at live Coinbase prices. Two groups, marked in `group`:

- `botsfolio_ai`: Botsfolio AI's own portfolios. `portfolio` is the name and `portfolio_url` its public page, where every order shows.
- `user_paper`: portfolios real users run with the AI on cryptos they picked. `portfolio` is an anonymous ID that stays the same for a portfolio. Nothing here identifies a user.

| Column | Meaning |
|---|---|
| `row_id` | This row's ID |
| `seal` | The seal that covers it |
| `time_utc` | When it traded, to the minute. Buys at the daily close show 00:00 UTC before November 25, 2026 and the day alone from then on |
| `asset_type`, `instrument` | What traded. `asset_type` is `crypto` today, and other assets would be new values in this same log |
| `currency` | What `price` is in |
| `strategy` | The Botsfolio strategy that placed the trade, by its public name. From trades made on November 21, 2026 (00:00 UTC): files sealed before then don't have this column, and earlier trades leave it empty |
| `side`, `price`, `quantity` | The trade. `price` is the market price, before the costs below |
| `fee_pct`, `slippage_pct` | The cost taken out of this trade, as a percent of its value |
| `corrects` | If set, this row replaces that `row_id`. Sealed rows are never edited |
| `signer` | The fingerprint of the key that signs the seals: `758189603fa8abd5` |

## Real-money trades

Real trades on real exchange accounts, after the exchange filled them. Each row has `time_utc`, `portfolio` (an anonymous ID that stays the same for a portfolio and never matches a paper ID), `strategy` (the Botsfolio strategy that placed the trade), `asset_type`, `instrument`, `currency`, `side`, `price` (the average fill price), `quantity`, `exchange`, `fee_pct` (the exchange's fee as a percent of the value traded), `corrects` and `signer`. A row never shows a name, email, account or order ID.

`portfolio`, `strategy` and `quantity` start with trades made from November 21, 2026 (00:00 UTC). Files sealed before then don't have these columns, and an earlier trade, or a correction of one, leaves them empty.

Seals written before these rows were published say `"published": false` for their real-money file. Its SHA-256 is in that seal, written at the time, so the file checks out the same way.

## Botsfolio AI vs Claude battle

Botsfolio AI and two Claude models, Claude Fable 5.1 and Claude Opus 5.5, each trade $50,000 of paper money in bitcoin and ether, with the same fees and one decision at every daily close. The standings: https://botsfolio.com/blog/can-claude-trade-crypto. This log starts at the first close every Claude model decided live, within 12 hours of that close.

Each row's `kind`:

- `close`: a player's value after the close, in `value_usd`. Holding both coins from the battle's start (`hold`) is in these rows too.
- `decision`: a Claude model's answer. `time_utc` is when it decided. Then the share of the portfolio it set for each coin, its stop prices, and its own note in full. `thinking_sha256` is the SHA-256 of its private reasoning, which stays private: if it is ever shown, it can be checked against this. `refused` true means the model gave no decision, so its portfolio stayed as it was.
- `trade`: a fill on either side. `price` includes the 0.01% slippage, and the 0.06% fee comes out separately. Claude's orders fill at the close, and a stop during the next day on 15-minute prices. Botsfolio AI's trades show what it did, never why, and its same-time trades in one coin are one row.

## Copy trading vs Botsfolio AI battle

Six players each start with $50,000 at the November 2, 2026 daily close: Botsfolio AI twice (bitcoin and ether, and five altcoins), holding half bitcoin and half ether, and one copier for each of Hyperliquid, Binance and OKX. A copier splits its money equally across that platform's top 10 traders by 30-day return that are still taking copiers, and picks again every 30 days. The standings: https://botsfolio.com/battle/copy-trading-vs-ai. `player` is one of `botsfolio`, `botsfolio_alts`, `hold`, `hyperliquid`, `binance` and `okx`, and `name` is how the battle page names it.

Each row's `kind`:

- `close`: a player's value after the close, in `value_usd`. Botsfolio AI's values are after Botsfolio's fee, and `fees_usd` is that fee so far. A close counts once every player has that day and every copier's picks have it settled, as on the battle page. OKX days end at 16:00 UTC; Binance's and Hyperliquid's at 00:00 UTC.
- `start`: what each Botsfolio AI player held at the start close: each coin's `quantity` at that close's `price`, and its cash (`instrument` is `USD`). It is a public paper portfolio's own holding scaled to $50,000, and its trades are that portfolio's trades scaled by the same factor.
- `trade`: a Botsfolio AI fill after the start. `price` includes the portfolio's slippage. Botsfolio AI's trades show what it did, never why, and its same-time trades in one coin are one row.
- `pick`: one trader a copier copies for one round: `round`, `rank`, `trader_url` (the trader's public page on its platform), `picked_ret30_pct` (its 30-day return when picked) and `profit_share_pct` (the share of gains the trader takes).
- `pick_day`: one pick's settled day: `pnl_usd` (the trader's profit that day), `balance_usd` (the balance it started the day with) and `day_return` (the first over the second; a gain above 200% is bad data and counts as 0, a loss never counts as more than -100%). Both 0 is a day the platform gave no settled figure for, counted as flat. A copier's value is its money split equally across its picks, each grown by its daily returns, less the trader's share of that pick's gain in the round. A round's money goes in on the first day that began no more than two hours before its picks were taken. A day already under way when they were picked doesn't count; its `pick_day` rows are only listed. Round 2 was picked at 00:40 UTC on December 4, so its money waited in cash on December 3 for every copier. On OKX it also waited through December 4, whose OKX day began at 16:00 UTC on December 3. A pick that closes stays where its last day left it.

The first file covers every day from the start up to its seal. A copier's day goes into the file only once it has settled: two reads of it give the same figures, at least five hours apart and after the platform's wait (an hour after the day ends for OKX and Hyperliquid, 12 hours for Binance). A Binance read also has to match every day already settled. A settled day never changes. A day still unsettled three days after it ended goes in as having no figure.

Correction of December 2026: one batch of correction rows went out with the switch to settled days. It replaced two things:

- Binance pick days from November 3 that had been read while Binance's chart was a day or two behind, about half of them. Each had carried the day before's result. They now hold Binance's own figure for each date, read when its chart was in step.
- Round 2's days that had begun before its picks were taken: December 3 for every copier and OKX's December 4. Their results were already in the 30-day returns the picks were chosen by. They no longer count.

So every Binance close from November 3 moved once, as did every copier's close from December 3.

## Botsfolio AI vs GPT battle

The same game as the Claude battle, against OpenAI's GPT-6 Astra and GPT-6 Sol: the same prompt, rules, answer format and costs, from the November 3, 2026 close. The standings: https://botsfolio.com/battle/botsfolio-ai-vs-gpt. The file has the Claude battle's columns and kinds, with `player` one of `botsfolio_ai`, `gpt_astra`, `gpt_sol` and `hold`.

- Botsfolio AI is the same public paper portfolio as in the Claude battle, scaled to $50,000 at the November 3 close with that day's fees added back, as on the battle page. `start` rows show what it held at that close (each coin's `quantity` at that close's `price`, and its cash as `instrument` `USD`). Its trades after that are the portfolio's trades scaled by the same factor.
- Holding buys half bitcoin and half ether at the November 3 close, paying the same fee and slippage, and never sells.

## Crypto perpetual paper trades

Paper trading of perpetual futures, long and short, simulated on Coinbase's spot prices for each coin. A strategy is built by Botsfolio or by a user (`built_by`), and anyone can run it: Botsfolio AI (its account: https://botsfolio.com/botsfolio-ai?tab=perp) or a real user's paper account (`run_by`), so a user running a Botsfolio strategy shows `Botsfolio` and `user`. Nothing here identifies a user, and a strategy a user built never shows its name.

Each position has an `open` row and, once it closes, a `close` row. A position that took profit in parts has one `close` row at the average price of its exits, so the two rows give the position's result.

| Column | Meaning |
|---|---|
| `row_id` | This row's ID |
| `seal` | The seal that covers it |
| `time_utc` | When it filled, to the minute. A close is at the end of the candle it happened in, on the strategy's `timeframe` (or the minute it was closed by hand), and goes out once that time has passed |
| `strategy` | The strategy's public name, or `User strategy` for one a user built |
| `strategy_id` | An anonymous ID for the strategy itself, the same on every trade of it whoever runs it. Group by it to check each strategy on its own |
| `built_by` | `Botsfolio` or `user` |
| `run_by` | `Botsfolio AI` or `user` |
| `account` | An anonymous ID for the paper account that traded, the same on all its trades. With `strategy_id`, it picks out one account's run of a strategy |
| `instrument` | The coin. Prices are in USD |
| `timeframe` | The candle size the strategy runs on |
| `direction` | `long` or `short` |
| `action` | `open` or `close` |
| `position` | An anonymous ID shared by one position's `open` and `close` rows |
| `price`, `quantity` | The simulated fill, before costs. `quantity` is in coins |
| `fee_pct`, `slippage_pct` | Each charged on the open and again on the close, as a percent of the position's value at its open price |
| `corrects` | If set, this row replaces that `row_id`. Sealed rows are never edited |
| `signer` | The fingerprint of the key that signs the seals: `758189603fa8abd5` |

A position's result in USD is (close price - open price) x quantity for a long, or (open price - close price) x quantity for a short, less 2 x (fee_pct + slippage_pct) / 100 x open price x quantity. Funding payments are not counted.

The first seal with this folder covers positions from before it: it shows those rows existed by that seal's time.

## Botsfolio AI vs grid bots battle

Four players on bitcoin with $50,000 each of paper money from the close of November 24, 2026, for a year: two spot grid bots, Botsfolio AI and holding bitcoin. The standings: https://botsfolio.com/battle/ai-vs-grid-bots. `player` is one of `grid_25`, `grid_50`, `botsfolio` and `hold`.

- The grid bots are the standard spot grid: `grid_25` spans 25% either side of the start price with 50 grids, `grid_50` spans 50% either side with 20 grids, both with equal dollars per grid and a 0.10% fee on every fill. Each grid buys at a level when the price falls to it and sells one level up when the price rises to that, on Coinbase's 1-minute BTC-USD candles. The range is set once at the start and never moved.
- `start` rows are each bot's first buy at the start close (the grids whose whole range is at or above the start price). `fill` rows are every grid fill after that, at the level's price: `level` is the grid number counting from the bottom and `fee_usd` the fee on it. `cash_usd` and `coin_qty` are the bot's cash and bitcoin right after it.
- Botsfolio AI is its public Bitcoin Cycle Trader paper portfolio, scaled to $50,000 at the start close. `start` rows show what it held there and its cash as `instrument` `USD`; its trades after that are the portfolio's trades scaled by the same factor.
- `close` rows are each player's value at a close, once every player has that day: a grid's cash plus its bitcoin at the last minute's close before 00:00 UTC, holding's bitcoin at that price and Botsfolio AI's value less Botsfolio's real-money fee on what it traded each month. Holding buys at the start close with one 0.10% fee.

## Botsfolio AI vs Congress battle

Fourteen players with $50,000 each of paper money from the US close of December 4, 2026, for a year: six ways of copying the stock purchases members of the US House of Representatives disclose, the two real funds that copy Congress (NANC and GOP), the S&P 500 (SPY) and the Nasdaq-100 (QQQ) held, and four Botsfolio AI US paper portfolios. The standings: https://botsfolio.com/battle/ai-vs-congress. `player` is one of `duo2x`, `duo25x`, `tdmax`, `td3x`, `everyone`, `clusters`, `committee`, `dip`, `big`, `best`, `nanc`, `gop`, `spy` and `qqq`.

- `report` rows are each House trade report (Periodic Transaction Report) the battle's reader found on the House Clerk's list, at the time it first saw it: `doc` is the Clerk's document number (the report is at https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/YEAR/DOC.pdf), `member` who filed it, `filed` its filing date and `instrument` whether it was read (`read`, or `paper` for a scanned report a machine can't read).
- `purchase` rows are the stock purchases in those reports that the copy rules can use (S&P 500 stocks), with `amount_from` the bottom of the range the member reported. A purchase joins the copies at the first close after the report was first seen, and at the copies' next weekly reset.
- `start` and `trade` rows are every trade of the copy and held players at a close, in shares (fractional) at the close price, with the 0.05% cost on it as `fee_usd`. The copies reset to their rule's targets at the first close of each week; the held funds put dividends back in.
- Botsfolio AI's four players are its US Duo 2x, US Duo 2.5x, US Tech Day Trader Max and US Tech Day Trader 3x paper portfolios, scaled to $50,000 at the start close: `start` rows are what each held there (cash as `instrument` `USD`), `trade` rows the portfolio's trades after that, scaled by the same factor.
- `close` rows are each player's value at a US close, once every player has that day.

## How to verify

**1. Who wrote it.** The key is published three ways, and only whoever controls botsfolio.com can change the first two:

- On the site: https://botsfolio.com/.well-known/botsfolio-records.json
- In DNS: `nslookup -type=TXT _botsfolio-records.botsfolio.com`
- Here: `public-key.pem`

The `signer` in every row, `758189603fa8abd5`, is the first 16 hex characters of the SHA-256 of the raw public key. It says which key to check. The signature is what shows that key signed.

**2. That nothing changed.** Each seal lists its files' SHA-256 and the SHA-256 of the seal before it, so editing or removing anything breaks every seal after it. Each seal is signed.

**3. When it existed.** Each `.ots` proof ties a seal to a Bitcoin block, which nobody can backdate. A proof completes a few hours after its seal. Check one with `verify.py`, or at https://opentimestamps.org. Seal 000001 covers trades from before it: it shows those rows existed by that seal's time.

From seal 000606 on, each seal also has a `.tsr` file: a timestamp of the seal's SHA-256 signed by a public timestamp authority seconds after the seal, so the time doesn't rest on Botsfolio's clock while the Bitcoin proof completes. `verify.py` reads each one and checks it is for its seal. With openssl installed it also checks the authority's signature on the newest 25 (`python verify.py --timestamps -1` checks all). By hand:

```
openssl ts -reply -in seals/NNNNNN.json.tsr -token_out -out token.der
openssl pkcs7 -inform DER -in token.der -print_certs -out chain.pem
openssl ts -verify -in seals/NNNNNN.json.tsr -data seals/NNNNNN.json -CAfile /etc/ssl/certs/ca-certificates.crt -untrusted chain.pem
```

For the US portfolios, `verify.py` also takes every position opened and closed on the same day and checks that the seal holding its entry was timestamped before the exit filled.

**4. The prices.** A paper buy at the daily close equals Coinbase's daily close when its time is 00:00 UTC, and is inside that day's Coinbase daily candle when it shows the day alone. A paper sell is inside that minute's Coinbase candle. `python verify.py --prices 25` checks the newest 25.

To run everything:

```
pip install cryptography
python verify.py
```

To check the newest signature in a few lines:

```python
import base64, json, urllib.request
from cryptography.hazmat.primitives.serialization import load_pem_public_key

get = lambda url: urllib.request.urlopen(url).read()
raw = "https://raw.githubusercontent.com/botsfolio/trading-records/main/"
key = json.loads(get("https://botsfolio.com/.well-known/botsfolio-records.json"))["publicKeyPem"]
latest = json.loads(get(raw + "latest.json"))
seal, signature = get(raw + latest["seal"]), base64.b64decode(get(raw + latest["signature"]))
load_pem_public_key(key.encode()).verify(signature, seal)  # raises if it doesn't match
print("signed by the key on botsfolio.com:", latest["seal"])
```

## License

The data here is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Use it freely and credit Botsfolio, with a link to https://botsfolio.com. Past results don't predict future ones.
