#!/usr/bin/env python3
"""Simple menu-driven manager for corrected_freezer_inventory.json.

Uses only the Python standard library. Changes are written back to the JSON file.
A plain-text report can be generated for printing.
"""

import json
import re
import shutil
from datetime import datetime
from pathlib import Path

DEFAULT_FILE = Path(r"C:\Users\kersc\OneDrive\George-files\corrected_freezer_inventory.json")
REPORT_FILE = Path(
    r"C:\Users\kersc\OneDrive\Documents\Git\Hello-World\freezer\freezer_inventory_report.txt"
)


def load_inventory(path=DEFAULT_FILE):
    if not path.exists():
        raise FileNotFoundError(f"Inventory file not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    migrated = False
    for category in data.get("categories", []):
        for item in category.get("items", []):
            if "name" not in item and "item" in item:
                item["name"] = item.pop("item")
                migrated = True
            if "size" not in item and "quantity_description" in item:
                item["size"] = item.pop("quantity_description")
                migrated = True
            if "quantity" not in item:
                size = item.get("size", "")
                if re.fullmatch(r"\d+\s+large\s+and\s+\d+\s+small", size):
                    quantity = sum(map(int, re.findall(r"\d+", size)))
                else:
                    groups = re.split(r";\s*|,\s*plus\s+", size)
                    quantity = sum(
                        int(match.group(1))
                        for group in groups
                        if (match := re.match(r"\s*(\d+)", group))
                    )
                item["quantity"] = quantity
                migrated = True
    data.setdefault("title", "Deep Freezer Inventory")
    data.setdefault("status", "working inventory")
    data.setdefault("categories", [])
    data.setdefault("notes", [])
    if migrated:
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    return data


def save_inventory(data, path=DEFAULT_FILE):
    # Keep one simple backup of the version that existed before this save.
    if path.exists():
        shutil.copy2(path, path.with_suffix(".json.bak"))
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def choose_category(data, allow_cancel=True):
    categories = data["categories"]
    if not categories:
        print("There are no categories yet.")
        return None
    print("\nCategories:")
    for i, cat in enumerate(categories, 1):
        print(f"  {i}. {cat['category']}")
    if allow_cancel:
        print("  0. Cancel")
    while True:
        raw = input("Choose a category number: ").strip()
        try:
            n = int(raw)
            if allow_cancel and n == 0:
                return None
            if 1 <= n <= len(categories):
                return categories[n - 1]
        except ValueError:
            pass
        print("Please enter a valid category number.")


def choose_item(category):
    items = category.get("items", [])
    if not items:
        print("That category has no items.")
        return None
    print(f"\nItems in {category['category']}:")
    for i, item in enumerate(items, 1):
        print(f"  {i}. {item['name']} - {item.get('size', '')} (quantity: {item.get('quantity', 0)})")
    print("  0. Cancel")
    while True:
        raw = input("Choose an item number: ").strip()
        try:
            n = int(raw)
            if n == 0:
                return None
            if 1 <= n <= len(items):
                return items[n - 1]
        except ValueError:
            pass
        print("Please enter a valid item number.")


def add_category(data):
    name = input("New category name: ").strip()
    if not name:
        print("No category added.")
        return False
    if any(c["category"].casefold() == name.casefold() for c in data["categories"]):
        print("That category already exists.")
        return False
    data["categories"].append({"category": name, "items": []})
    print(f"Added category: {name}")
    return True


def rename_category(data):
    cat = choose_category(data)
    if not cat:
        return False
    new_name = input(f"New name for '{cat['category']}': ").strip()
    if not new_name:
        print("Category not changed.")
        return False
    cat["category"] = new_name
    print("Category renamed.")
    return True


def remove_category(data):
    cat = choose_category(data)
    if not cat:
        return False
    item_count = len(cat.get("items", []))
    answer = input(f"Delete '{cat['category']}' and its {item_count} item(s)? Type YES to confirm: ").strip()
    if answer != "YES":
        print("Category not removed.")
        return False
    data["categories"].remove(cat)
    print("Category removed.")
    return True


def add_item(data):
    cat = choose_category(data)
    if not cat:
        return False
    name = input("Item name: ").strip()
    if not name:
        print("No item added.")
        return False
    size = input("Item size or description: ").strip()
    quantity = input_quantity("Quantity: ")
    cat.setdefault("items", []).append({"name": name, "size": size, "quantity": quantity})
    print(f"Added {name} to {cat['category']}.")
    return True


def input_quantity(prompt, allow_blank=False):
    while True:
        raw = input(prompt).strip()
        if allow_blank and not raw:
            return None
        try:
            quantity = int(raw)
            if quantity >= 0:
                return quantity
        except ValueError:
            pass
        print("Please enter a non-negative whole number.")


def modify_item(data):
    cat = choose_category(data)
    if not cat:
        return False
    item = choose_item(cat)
    if not item:
        return False
    print(f"Current item: {item['name']}")
    print(f"Current size: {item.get('size', '')}")
    print(f"Current quantity: {item.get('quantity', 0)}")
    print("Press Enter to leave a field unchanged.")
    new_name = input("New item name: ").strip()
    new_size = input("New size or description: ").strip()
    new_quantity = input_quantity("New quantity: ", allow_blank=True)
    changed = False
    if new_name:
        item["name"] = new_name
        changed = True
    if new_size:
        item["size"] = new_size
        changed = True
    if new_quantity is not None:
        item["quantity"] = new_quantity
        changed = True
    print("Item updated." if changed else "No change made.")
    return changed


def remove_item(data):
    cat = choose_category(data)
    if not cat:
        return False
    item = choose_item(cat)
    if not item:
        return False
    answer = input(f"Delete '{item['name']}'? Type YES to confirm: ").strip()
    if answer != "YES":
        print("Item not removed.")
        return False
    cat["items"].remove(item)
    print("Item removed.")
    return True


def list_inventory(data):
    print(f"\n{data['title']}")
    print("=" * len(data["title"]))
    for cat in data["categories"]:
        print(f"\n{cat['category']}")
        print("-" * len(cat["category"]))
        for item in cat.get("items", []):
            print(f"{item['name']}: {item.get('size', '')} (quantity: {item.get('quantity', 0)})")


def create_report(data, path=REPORT_FILE):
    lines = [data["title"], "=" * len(data["title"]), ""]
    for cat in data["categories"]:
        lines.extend([cat["category"], "-" * len(cat["category"])])
        for item in cat.get("items", []):
            lines.append(f"{item['name']}: {item.get('size', '')} (quantity: {item.get('quantity', 0)})")
        lines.append("")
    notes = data.get("notes", [])
    if notes:
        lines.extend(["Notes", "-----"])
        lines.extend(f"- {note}" for note in notes)
        lines.append("")
    lines.append(f"Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Printable report created: {path}")


def main():
    try:
        data = load_inventory()
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"Cannot open inventory: {exc}")
        print(f"Ensure corrected_freezer_inventory.json exists at {DEFAULT_FILE}.")
        return

    dirty = False
    while True:
        print("\nFREEZER INVENTORY MANAGER")
        print("1. View inventory")
        print("2. Add item")
        print("3. Change item name, size, or quantity")
        print("4. Remove item")
        print("5. Add category")
        print("6. Rename category")
        print("7. Remove category")
        print("8. Create printable text report")
        print("9. Save now")
        print("0. Save and exit")
        choice = input("Choice: ").strip()

        if choice == "1":
            list_inventory(data)
        elif choice == "2":
            dirty = add_item(data) or dirty
        elif choice == "3":
            dirty = modify_item(data) or dirty
        elif choice == "4":
            dirty = remove_item(data) or dirty
        elif choice == "5":
            dirty = add_category(data) or dirty
        elif choice == "6":
            dirty = rename_category(data) or dirty
        elif choice == "7":
            dirty = remove_category(data) or dirty
        elif choice == "8":
            create_report(data)
        elif choice == "9":
            save_inventory(data)
            dirty = False
            print("Inventory saved.")
        elif choice == "0":
            if dirty:
                save_inventory(data)
                print("Inventory saved.")
            print("Goodbye.")
            break
        else:
            print("Please choose a number from 0 through 9.")


if __name__ == "__main__":
    main()
