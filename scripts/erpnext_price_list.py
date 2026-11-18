"""Load the service catalog in references/erpnext-services.json into ERPNext.

Creates missing Items and sets their price on the catalog's price list.
Dry run by default. Pass --apply to write. Never deletes anything.
Needs read, write and create on Item and Item Price, and read on Price List.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from erpnext_check import ENV_PATH, load_env

CATALOG = Path(__file__).resolve().parent.parent / "references" / "erpnext-services.json"


class Client:
    def __init__(self, base, auth):
        self.base, self.auth = base, auth

    def call(self, path, params=None, body=None, method="GET"):
        url = f"{self.base}{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Authorization": self.auth, "Accept": "application/json", "User-Agent": "serlink-aios/1.0"}
        if data:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)

    def find(self, doctype, filters, fields='["name"]'):
        return self.call("/api/resource/" + urllib.parse.quote(doctype),
                         {"filters": json.dumps(filters), "fields": fields})["data"]

    def insert(self, doctype, doc):
        return self.call("/api/resource/" + urllib.parse.quote(doctype), body=doc, method="POST")["data"]

    def update(self, doctype, name, doc):
        path = f"/api/resource/{urllib.parse.quote(doctype)}/{urllib.parse.quote(name)}"
        return self.call(path, body=doc, method="PUT")["data"]


def main():
    apply = "--apply" in sys.argv
    env = load_env(ENV_PATH)
    base = env.get("ERPNEXT_URL", "").rstrip("/")
    if not (base and env.get("ERPNEXT_API_KEY") and env.get("ERPNEXT_API_SECRET")):
        sys.exit("Missing ERPNEXT_URL, ERPNEXT_API_KEY, or ERPNEXT_API_SECRET in .env")
    erp = Client(base, f"token {env['ERPNEXT_API_KEY']}:{env['ERPNEXT_API_SECRET']}")
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    price_list = catalog["price_list"]

    try:
        if not erp.find("Price List", [["name", "=", price_list]]):
            sys.exit(f"Price list '{price_list}' not found in ERPNext.")
    except urllib.error.HTTPError as error:
        sys.exit(f"Cannot read Price List (HTTP {error.code}). Check the API user's permissions.")

    print("APPLYING" if apply else "DRY RUN (pass --apply to write)")
    for item in catalog["items"]:
        try:
            exists = erp.find("Item", [["name", "=", item["code"]]])
            if not exists:
                print(f"  create item  {item['code']}  {item['name']}")
                if apply:
                    erp.insert("Item", {
                        "item_code": item["code"], "item_name": item["name"], "item_group": catalog["item_group"],
                        "stock_uom": item["uom"], "is_stock_item": 0, "include_item_in_manufacturing": 0,
                        "is_sales_item": 1, "is_purchase_item": 0, "description": item["description"],
                    })
            prices = erp.find("Item Price", [["item_code", "=", item["code"]], ["price_list", "=", price_list]],
                              '["name","price_list_rate"]')
            if not prices:
                print(f"  set price    {item['code']}  {item['rate']:,}")
                if apply:
                    erp.insert("Item Price", {"item_code": item["code"], "price_list": price_list,
                                              "price_list_rate": item["rate"]})
            elif prices[0]["price_list_rate"] != item["rate"]:
                print(f"  change price {item['code']}  {prices[0]['price_list_rate']:,} -> {item['rate']:,}")
                if apply:
                    erp.update("Item Price", prices[0]["name"], {"price_list_rate": item["rate"]})
            else:
                print(f"  ok           {item['code']}  {item['rate']:,}")
        except urllib.error.HTTPError as error:
            detail = error.read().decode(errors="replace")[:200]
            sys.exit(f"Stopped at {item['code']}: HTTP {error.code} {detail}")


if __name__ == "__main__":
    main()
