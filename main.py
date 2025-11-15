import gspread, tomllib, sans, time, os, gzip, typing, tqdm
from oauth2client.service_account import ServiceAccountCredentials
import xml.etree.ElementTree as ET

def normalize(name: str) -> str:
    return name.lower().replace(" ", "_")

def download_nation_data_dump() -> None:
    print("[*] Downloading latest nation data dump")

    with sans.stream("GET", sans.NationsDump()) as r:
        r.raise_for_status()
        with open("nations.xml.gz", 'wb') as f:
            for chunk in r.iter_bytes(chunk_size=8192):
                f.write(chunk)

    print("[*] Decompressing latest nation data dump")

    with gzip.open("nations.xml.gz", 'rb') as f:
        file_content = f.read()
        with open("nations.xml", 'wb') as output:
            output.write(file_content)
    
    os.remove("nations.xml.gz")

def parse_nation_data(path) -> dict[str, typing.Tuple]:
    print("[*] Parsing latest nation data dump")

    tree = ET.parse(path)
    root = tree.getroot()

    nation_data = {}
    delegates = {}
    nations = root.findall("./NATION")

    for nation in tqdm.tqdm(nations, desc="[*] Parsing nations"):
        name = normalize(nation.find("NAME").text)
        unstatus = nation.find("UNSTATUS").text
        region = normalize(nation.find("REGION").text)
        login = int(nation.find("LASTLOGIN").text)

        wa = True
        if unstatus == "Non-member":
            wa = False
        if unstatus == "WA Delegate":
            endos = nation.find("ENDORSEMENTS").text
            if endos is None:
                delegates[region] = (name, set())
            else:
                delegates[region] = (name, set(endos.split(",")))

        nation_data[name] = (region, wa, login)

    return (nation_data, delegates)

def open_spreadsheet(url):
    scope = [
        'https://www.googleapis.com/auth/spreadsheets'
    ]

    credentials = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', scope)
    client = gspread.authorize(credentials)

    return client.open_by_url(url)

def read_config(path):
    with open(path, "rb") as f:
        data = tomllib.load(f)
        return data
    
def check_alive(name, nations, regions, delegates):
    if name in nations:
        return "Yes"
    return "No"

def check_in_region(name, nations, regions, delegates):
    if name in nations:
        if nations[name][0] in regions:
            return "Yes"
        return "No"
    return ""

def check_region(name, nations, regions, delegates):
    if name in nations:
        return nations[name][0]
    return ""

def check_in_wa(name, nations, regions, delegates):
    if name in nations:
        if nations[name][1]:
            return "Yes"
        return "No"
    return ""

def check_last_login(name, nations, regions, delegates):
    if name in nations:
        last_login = nations[name][2]
        days_since_last_login = (int(time.time()) - last_login) // 86400
        if days_since_last_login <= 0:
            return "less than a day ago"
        return f"{days_since_last_login} days ago"
    return ""

def check_endo_del(name, nations, regions, delegates):
    if name in nations:
        region = nations[name][0]
        if region not in regions:
            return ""
        if region in delegates:
            if name == delegates[region][0]:
                return "Delegate"
            if name in delegates[region][1]:
                return "Yes"
            return "No"
    return ""

def main():
    print("[*] Parsing config")
    config = read_config("config.toml")

    sans.set_agent(f"citcheck by Merethin, used by {config['config']['user_agent']}")

    print("[*] Downloading and parsing nation data dump")
    download_nation_data_dump()
    nations, delegates = parse_nation_data("nations.xml")
    regions = config['config']['regions']

    print("[*] Opening spreadsheet")
    spreadsheet = open_spreadsheet(config['config']['url'])

    sheets = config['sheet']

    for worksheet_name, rows in sheets.items():
        print(f"[*] Processing worksheet {worksheet_name}")
        sheet = spreadsheet.worksheet(worksheet_name)

        cells_to_update = []

        for title, settings in rows.items():
            print(f"[*] Processing check {title}")
            values = sheet.col_values(settings['nation'])
            for index, nation_name in enumerate(values):
                if index == 0:
                    continue

                if nation_name == None:
                    continue

                cols = {
                    "alive": check_alive,
                    "in_region": check_in_region,
                    "region": check_region,
                    "in_wa": check_in_wa,
                    "endo_del": check_endo_del,
                    "last_login": check_last_login,
                }

                for col_name, check_fn in cols.items():
                    col = settings.get(col_name)
                    if col:
                        value = check_fn(normalize(nation_name), nations, regions, delegates)
                        cells_to_update.append(gspread.Cell(index + 1, col, value))

        print(f"[*] Updating cells for worksheet {worksheet_name}")

        sheet.update_cells(cells_to_update)

if __name__ == "__main__":
    main()