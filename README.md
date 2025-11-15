# citcheck

A small Python script to update a spreadsheet of NS nation names with whether the nations are alive, in the WA, in a specific region or regions, endorsing a delegate...

## Setting up

You'll need a Google account witn the Google Cloud Platform enabled.

Next, create a project, enable the Google Sheets API, and create a service account.

Download the key for that account as JSON and save it in the folder as "credentials.json".

Find the "client_email" in that JSON file and add it with "Editor" access to the spreadsheet you want to use for this.

Set up a Python virtual environment, install dependencies with `pip install -r requirements.txt`.

Create a `config.toml` file. It should look like this: 

```
[config]
url = "<SPREADSHEET URL>"
regions = ["starlight", "horizon"]
user_agent = "<YOUR MAIN NATION NAME>"

[sheet.Sheet1]
resident = { nation = 2, alive = 8, in_region = 9, region = 10, last_login = 14 }
wa_nation = { nation = 3, in_wa = 11, region = 12, endo_del = 13 }

[sheet.Sheet2]
resident = { nation = 2, alive = 5, in_region = 6, region = 7, in_wa = 9, endo_del = 10, last_login = 11 }
```

You can provide several sheets to inspect, each one should be headed by [sheet.SHEET_NAME].
Inside each sheet, you can run "checks" on several columns of nations - add one object per column. The name doesn't matter.

Here, the "resident" check goes through the nations in column 2 (or "B" in the Sheets UI), and writes:
- Whether the nation exists / is alive to the corresponding cell in column 8 ("H") - `alive`
- Whether the nation is in one of the regions specified in the "config.regions" array to the corresponding cell in column 9 ("I") - `in_region`
- Which region the nation resides in to the corresponding cell in column 10 ("J") - `region`
- The last time the nation logged in, in the "{x} days ago" format (or "less than a day ago"), to the corresponding cell in column 14 ("N") - `last_login`

The "wa_nation" check goes through the nations in column _3_ instead ("C" in the Sheets UI):
- Whether the nation is a WA member to the corresponding cell in column 11 ("K") - `is_wa`
- Which region the nation resides in to the corresponding cell in column 12 ("L") - `region`
- Whether the nation is endorsing their nation's delegate, given they're in one of the regions specified in the "config.regions" array, to the corresponding cell in column 13 ("M") - `endo_del`

## Running

`python main.py`

Preferably through cron or other way to schedule so that the sheet is periodically updated. 

This script extracts data from the daily data dumps, meaning that the information is only accurate as of last major update, and you should only run it once every 24 hours, preferably shortly after major. 