from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
from datetime import datetime, timedelta
import statistics
import os
from urllib.parse import urljoin

CHROMEDRIVER_PATH = r"C:\Users\matthew.lemmo\Downloads\chromedriver-win64\chromedriver.exe"
ECMS_URL = "https://www.ecms.penndot.pa.gov/ECMS/"
USERNAME = "mbj_matthewlemmo"
PASSWORD = "08061Clyde2016!"
ITEMS_OUTPUT_FILE = r"C:\Users\matthew.lemmo\Downloads\ECMS_ALL_Items.csv"
PRICE_ANALYSIS_FILE = r"C:\Users\matthew.lemmo\Downloads\ECMS_ALL_Price_Analysis.csv"
DEBUG_DIR = r"C:\Users\matthew.lemmo\Downloads\DEBUG_ECMS"
FILTER_DISTRICT = "06"

os.makedirs(DEBUG_DIR, exist_ok=True)

options = webdriver.ChromeOptions()
service = Service(CHROMEDRIVER_PATH)
driver = webdriver.Chrome(service=service, options=options)

def clean_text(text):
    if not text:
        return ''
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def save_debug_page(page_name, soup):
    """Save complete debug info"""
    with open(f"{DEBUG_DIR}/{page_name}_DEBUG.txt", 'w', encoding='utf-8') as f:
        f.write(f"PAGE: {page_name}\n")
        f.write("="*80 + "\n\n")

        # All form elements
        f.write("FORM ELEMENTS:\n")
        f.write("-"*80 + "\n")
        inputs = soup.find_all(['input', 'select', 'button', 'textarea'])
        for inp in inputs:
            inp_type = inp.get('type', '')
            inp_name = inp.get('name', '')
            inp_id = inp.get('id', '')
            inp_value = inp.get('value', '')

            f.write(f"\n{inp.name.upper()}\n")
            if inp_id:
                f.write(f"  ID: {inp_id}\n")
            if inp_name:
                f.write(f"  Name: {inp_name}\n")
            if inp_type:
                f.write(f"  Type: {inp_type}\n")
            if inp_value:
                f.write(f"  Value: {inp_value[:60]}\n")

            # For select, show options
            if inp.name == 'select':
                options_list = inp.find_all('option')
                f.write(f"  Options: {len(options_list)}\n")
                for opt in options_list:
                    f.write(f"    - {opt.get('value', '')}: {opt.get_text()}\n")

        # All buttons and links
        f.write("\n\n" + "="*80 + "\n")
        f.write("BUTTONS & LINKS:\n")
        f.write("-"*80 + "\n")
        for elem in soup.find_all(['button', 'a', 'input']):
            elem_text = clean_text(elem.get_text())
            elem_id = elem.get('id', '')
            elem_name = elem.get('name', '')
            elem_onclick = elem.get('onclick', '')
            elem_href = elem.get('href', '')
            elem_value = elem.get('value', '')

            if elem_text or elem_id or elem_name:
                f.write(f"\n{elem.name.upper()}\n")
                if elem_text:
                    f.write(f"  Text: {elem_text[:60]}\n")
                if elem_id:
                    f.write(f"  ID: {elem_id}\n")
                if elem_name:
                    f.write(f"  Name: {elem_name}\n")
                if elem_value:
                    f.write(f"  Value: {elem_value[:60]}\n")
                if elem_onclick:
                    f.write(f"  ONCLICK: {elem_onclick[:80]}\n")
                if elem_href:
                    f.write(f"  HREF: {elem_href[:80]}\n")

def is_valid_item_code(code, prefix):
    pattern = rf'^{re.escape(prefix)}-\d{{4}}$'
    return bool(re.match(pattern, code))

def remove_outliers(prices_list, records_list):
    """Remove outliers using IQR method"""
    if len(prices_list) < 4:
        return prices_list, records_list

    sorted_prices = sorted(prices_list)
    n = len(sorted_prices)

    q1_idx = n // 4
    q3_idx = (3 * n) // 4

    q1 = sorted_prices[q1_idx]
    q3 = sorted_prices[q3_idx]
    iqr = q3 - q1

    lower_bound = q1 - (1.5 * iqr)
    upper_bound = q3 + (1.5 * iqr)

    filtered_prices = []
    filtered_records = []

    for price, record in zip(prices_list, records_list):
        if lower_bound <= price <= upper_bound:
            filtered_prices.append(price)
            filtered_records.append(record)

    return filtered_prices, filtered_records

def handle_alert():
    try:
        alert = WebDriverWait(driver, 2).until(EC.alert_is_present())
        alert.accept()
        time.sleep(1)
    except:
        pass

def discover_prefixes():
    """Discover all available prefixes"""
    print("\n[DISCOVERY] Finding all available prefixes...")
    
    try:
        # Navigate to Master Items
        cp_tab = driver.find_element(By.LINK_TEXT, "Construction Projects")
        cp_tab.click()
        time.sleep(2)

        resources = driver.find_element(By.XPATH, "//a[contains(text(), 'Resources')]")
        ActionChains(driver).move_to_element(resources).perform()
        time.sleep(2)

        master_items = driver.find_element(By.LINK_TEXT, "Master Items")
        master_items.click()
        time.sleep(4)

        # Advanced Search
        advanced_link = driver.find_element(By.LINK_TEXT, "Advanced Search")
        advanced_link.click()
        time.sleep(3)

        # Open Prefix Lookup
        lookup_btn = driver.find_element(By.XPATH, "//img[@alt='Find Item Prefix']")
        lookup_btn.click()
        time.sleep(4)

        soup = BeautifulSoup(driver.page_source, 'html.parser')
        save_debug_page("00_PREFIX_DISCOVERY", soup)

        # Extract prefixes from all TDs
        all_prefixes = set()
        all_tds = soup.find_all('td')

        for td in all_tds:
            prefix_text = clean_text(td.text).strip()
            # Prefixes are 4 digits
            if prefix_text and len(prefix_text) == 4 and prefix_text.isdigit():
                all_prefixes.add(prefix_text)

        all_prefixes = sorted(list(all_prefixes))
        print(f"  ✓ Discovered {len(all_prefixes)} prefixes")
        print(f"  Prefixes: {all_prefixes[:20]}... (showing first 20)")
        
        return all_prefixes

    except Exception as e:
        print(f"  ❌ Error discovering prefixes: {str(e)}")
        return []

try:
    print("="*80)
    print("ECMS COMPLETE CATALOG - ALL PREFIXES & ITEMS")
    print("="*80)

    print("\n[1] LOGIN")
    driver.get(ECMS_URL)
    time.sleep(2)
    driver.find_element(By.NAME, "userid").send_keys(USERNAME)
    driver.find_element(By.NAME, "password").send_keys(PASSWORD)
    driver.find_element(By.NAME, "login").click()
    time.sleep(3)
    handle_alert()
    print("  ✓ Logged in")

    # DISCOVER ALL PREFIXES
    all_prefixes = discover_prefixes()
    
    if not all_prefixes:
        print("❌ No prefixes found. Exiting.")
        driver.quit()
        exit()

    all_items_list = []
    all_price_analysis = []

    # PROCESS EACH PREFIX
    for prefix_idx, test_prefix in enumerate(all_prefixes):
        print(f"\n{'='*80}")
        print(f"[{prefix_idx+1}/{len(all_prefixes)}] PREFIX: {test_prefix}")
        print(f"{'='*80}")

        try:
            print("\n[2] NAVIGATE TO MASTER ITEMS")
            cp_tab = driver.find_element(By.LINK_TEXT, "Construction Projects")
            cp_tab.click()
            time.sleep(2)

            resources = driver.find_element(By.XPATH, "//a[contains(text(), 'Resources')]")
            ActionChains(driver).move_to_element(resources).perform()
            time.sleep(2)

            master_items = driver.find_element(By.LINK_TEXT, "Master Items")
            master_items.click()
            time.sleep(4)
            print("  ✓ Master Items loaded")

            print("\n[3] ADVANCED SEARCH")
            advanced_link = driver.find_element(By.LINK_TEXT, "Advanced Search")
            advanced_link.click()
            time.sleep(3)

            print("\n[4] PREFIX LOOKUP")
            lookup_btn = driver.find_element(By.XPATH, "//img[@alt='Find Item Prefix']")
            lookup_btn.click()
            time.sleep(4)

            soup = BeautifulSoup(driver.page_source, 'html.parser')

            print(f"\n[5] SELECT {test_prefix}")
            all_tds = soup.find_all('td')

            found_prefix = False
            for i, td in enumerate(all_tds):
                if td.text.strip() == test_prefix:
                    for j in range(i-1, max(0, i-5), -1):
                        button = all_tds[j].find('a', href=lambda x: x and 'addReturn' in x)
                        if button:
                            href = button.get('href', '')
                            if 'rowNum=' in href:
                                row_num = href.split('rowNum=')[-1]
                                xpath = f"//a[contains(@href, 'rowNum={row_num}')]"
                                button_element = driver.find_element(By.XPATH, xpath)
                                button_element.click()
                                time.sleep(5)
                                found_prefix = True
                                break
                    break

            if not found_prefix:
                print(f"  ⚠️ Prefix {test_prefix} not found in lookup")
                continue

            print("  ✓ Prefix selected")

            print("\n[6] SEARCH")
            search_btn = driver.find_element(By.ID, "buttonBar2_Link")
            search_btn.click()
            time.sleep(5)

            soup = BeautifulSoup(driver.page_source, 'html.parser')
            save_debug_page(f"PREFIX_{test_prefix}_SEARCH", soup)

            print("\n[7] EXTRACT ITEMS")
            all_tables = soup.find_all('table')

            items_list = []

            for table in all_tables:
                rows = table.find_all('tr')
                if len(rows) < 2:
                    continue

                valid_item_rows = []
                for row in rows:
                    cells = row.find_all('td')
                    if not cells:
                        continue

                    first_cell_text = clean_text(cells[0].get_text())
                    if is_valid_item_code(first_cell_text, test_prefix):
                        valid_item_rows.append(row)

                if valid_item_rows:
                    print(f"  Found {len(valid_item_rows)} items\n")

                    for row in valid_item_rows:
                        cells = row.find_all('td')

                        item_code = clean_text(cells[0].get_text())
                        description = clean_text(cells[2].get_text()) if len(cells) > 2 else ''
                        uom = clean_text(cells[3].get_text()) if len(cells) > 3 else ''
                        status = clean_text(cells[4].get_text()) if len(cells) > 4 else ''
                        use_from = clean_text(cells[5].get_text()) if len(cells) > 5 else ''
                        use_to = clean_text(cells[6].get_text()) if len(cells) > 6 else ''

                        items_list.append({
                            'Prefix': test_prefix,
                            'Item_Code': item_code,
                            'Description': description,
                            'UOM': uom,
                            'Status': status,
                            'Use_From': use_from,
                            'Use_To': use_to
                        })

                        print(f"    ✓ {item_code}")
                    break

            # Save items
            if items_list:
                all_items_list.extend(items_list)
                print(f"\n  ✓ Added {len(items_list)} items to catalog")

            # EXTRACT PRICE HISTORY FOR EACH ITEM
            print(f"\n[8] EXTRACT PRICE HISTORY")
            
            for item_idx, item in enumerate(items_list):
                item_code = item['Item_Code']
                item_prefix = item['Prefix']

                print(f"  [{item_idx+1}/{len(items_list)}] {item_code}...", end="")

                try:
                    # Navigate to price history
                    print(" [Nav]", end="")
                    driver.get("https://www.ecms.penndot.pa.gov/ECMS/SVITMPriceHistory?action=ShowSearch")
                    time.sleep(4)
                    handle_alert()

                    soup = BeautifulSoup(driver.page_source, 'html.parser')
                    save_debug_page(f"ITEM_{item_code}", soup)

                    # Clear form
                    print(" [Clear]", end="")
                    try:
                        prefix_input = driver.find_element(By.NAME, "ITEM_PREFIX")
                        prefix_input.clear()
                        prefix_input.send_keys(Keys.CONTROL + "a")
                        prefix_input.send_keys(Keys.DELETE)
                        time.sleep(0.5)

                        item_num_input = driver.find_element(By.NAME, "ITEM_NUMBER")
                        item_num_input.clear()
                        item_num_input.send_keys(Keys.CONTROL + "a")
                        item_num_input.send_keys(Keys.DELETE)
                        time.sleep(0.5)

                        try:
                            district_select = Select(driver.find_element(By.NAME, "DISTRICT_LIST"))
                            district_select.select_by_index(0)
                            time.sleep(0.5)
                        except:
                            pass
                    except Exception as e:
                        pass

                    # Fill form
                    print(" [Fill]", end="")
                    prefix_input = driver.find_element(By.NAME, "ITEM_PREFIX")
                    prefix_input.send_keys(item_prefix)
                    time.sleep(1)

                    item_number = item_code.split('-')[1]
                    item_num_input = driver.find_element(By.NAME, "ITEM_NUMBER")
                    item_num_input.send_keys(item_number)
                    time.sleep(1)

                    # Select district
                    print(" [Dist]", end="")
                    try:
                        district_select = Select(driver.find_element(By.NAME, "DISTRICT_LIST"))
                        district_select.select_by_value(FILTER_DISTRICT)
                        time.sleep(1)
                    except:
                        pass

                    time.sleep(2)

                    # Search
                    print(" [Search]", end="")
                    search_btn = driver.find_element(By.XPATH, "//img[@src='images/i_search.gif']/..")
                    search_btn.click()
                    time.sleep(6)

                    # Extract results
                    soup = BeautifulSoup(driver.page_source, 'html.parser')
                    save_debug_page(f"RESULTS_{item_code}", soup)

                    price_records = []
                    tables = soup.find_all('table')

                    for table in tables:
                        rows = table.find_all('tr')

                        for row in rows:
                            cells = row.find_all('td')
                            if len(cells) < 2:
                                continue

                            row_text = clean_text(row.get_text())

                            if 'Records' in row_text or 'Page' in row_text or 'Project' in row_text or len(row_text) < 5:
                                continue

                            cell_texts = [clean_text(c.get_text()) for c in cells]

                            project = cell_texts[0] if len(cell_texts) > 0 else ''
                            district = cell_texts[1] if len(cell_texts) > 1 else ''
                            lot = cell_texts[2] if len(cell_texts) > 2 else ''
                            quantity = cell_texts[3] if len(cell_texts) > 3 else ''
                            unit_of_measure = cell_texts[4] if len(cell_texts) > 4 else ''
                            bid_rank = cell_texts[5] if len(cell_texts) > 5 else ''
                            unit_price = cell_texts[6] if len(cell_texts) > 6 else ''

                            price = None
                            if unit_price:
                                price_match = re.search(r'\$?([\d,]+\.?\d*)', unit_price)
                                if price_match:
                                    try:
                                        price = float(price_match.group(1).replace(',', ''))
                                    except:
                                        pass

                            entry_date = ''
                            date_match = re.search(r'\d{1,2}/\d{1,2}/\d{4}', lot)
                            if date_match:
                                entry_date = date_match.group()

                            if entry_date and price:
                                price_records.append({
                                    'Entry_Date': entry_date,
                                    'Project': project,
                                    'District': district,
                                    'Lot': lot,
                                    'Quantity': quantity,
                                    'Unit_of_Measure': unit_of_measure,
                                    'Bid_Rank': bid_rank,
                                    'Unit_Price': price
                                })

                    # Calculate statistics
                    if price_records:
                        # Remove duplicates
                        seen = set()
                        unique_records = []
                        for record in price_records:
                            key = (record['Project'], record['Entry_Date'], record['Unit_Price'])
                            if key not in seen:
                                seen.add(key)
                                unique_records.append(record)

                        price_records = unique_records

                        today = datetime.now()
                        three_years_ago = today - timedelta(days=1095)
                        five_years_ago = today - timedelta(days=1825)

                        prices_3yr = []
                        prices_5yr = []
                        records_3yr = []
                        records_5yr = []

                        for record in price_records:
                            try:
                                entry_date = datetime.strptime(record['Entry_Date'], '%m/%d/%Y')
                                price = record['Unit_Price']

                                if entry_date >= three_years_ago:
                                    prices_3yr.append(price)
                                    records_3yr.append(record)

                                if entry_date >= five_years_ago:
                                    prices_5yr.append(price)
                                    records_5yr.append(record)
                            except:
                                continue

                        # Remove outliers
                        if prices_3yr:
                            prices_3yr_clean, records_3yr_clean = remove_outliers(prices_3yr, records_3yr)

                            if prices_3yr_clean:
                                avg_price = sum(prices_3yr_clean) / len(prices_3yr_clean)
                                stddev = statistics.stdev(prices_3yr_clean) if len(prices_3yr_clean) > 1 else 0
                                data_source = '3 Years'
                                count = len(prices_3yr_clean)
                            else:
                                avg_price = 0
                                stddev = 0
                                data_source = '3 Years (All outliers)'
                                count = 0
                        elif prices_5yr:
                            prices_5yr_clean, records_5yr_clean = remove_outliers(prices_5yr, records_5yr)

                            if prices_5yr_clean:
                                avg_price = sum(prices_5yr_clean) / len(prices_5yr_clean)
                                stddev = statistics.stdev(prices_5yr_clean) if len(prices_5yr_clean) > 1 else 0
                                data_source = '5 Years'
                                count = len(prices_5yr_clean)
                            else:
                                avg_price = 0
                                stddev = 0
                                data_source = '5 Years (All outliers)'
                                count = 0
                        else:
                            avg_price = 0
                            stddev = 0
                            data_source = 'Insufficient Data'
                            count = 0

                        all_price_analysis.append({
                            'Item_Code': item_code,
                            'Total_Records': len(price_records),
                            'Records_Used': count,
                            'Avg_Price': round(avg_price, 2),
                            'StdDev': round(stddev, 2),
                            'Data_Source': data_source
                        })

                        print(f" ✓ Avg: ${avg_price:.2f}")
                    else:
                        print(" ⚠️ No data")
                        all_price_analysis.append({
                            'Item_Code': item_code,
                            'Total_Records': 0,
                            'Records_Used': 0,
                            'Avg_Price': 0,
                            'StdDev': 0,
                            'Data_Source': 'No Data'
                        })

                except Exception as e:
                    print(f" ❌ {str(e)[:30]}")
                    all_price_analysis.append({
                        'Item_Code': item_code,
                        'Total_Records': 0,
                        'Records_Used': 0,
                        'Avg_Price': 0,
                        'StdDev': 0,
                        'Data_Source': f'Error: {str(e)[:20]}'
                    })

        except Exception as e:
            print(f"  ❌ Error processing prefix {test_prefix}: {str(e)[:50]}")
            continue

    # FINAL SAVE
    print(f"\n{'='*80}")
    print(f"✅ COMPLETE")
    print(f"{'='*80}\n")

    if all_items_list:
        items_df = pd.DataFrame(all_items_list)
        items_df = items_df.drop_duplicates(subset=['Item_Code'])
        items_df.to_csv(ITEMS_OUTPUT_FILE, index=False)
        print(f"✓ Saved {len(items_df)} unique items to {ITEMS_OUTPUT_FILE}")

    if all_price_analysis:
        analysis_df = pd.DataFrame(all_price_analysis)
        analysis_df = analysis_df.drop_duplicates(subset=['Item_Code'])
        analysis_df.to_csv(PRICE_ANALYSIS_FILE, index=False)
        print(f"✓ Saved {len(analysis_df)} price analyses to {PRICE_ANALYSIS_FILE}")
        
        print(f"\nSummary:")
        print(f"  Total Prefixes: {len(all_prefixes)}")
        print(f"  Total Items: {len(items_df)}")
        print(f"  Total with Price Data: {len(analysis_df[analysis_df['Avg_Price'] > 0])}")

finally:
    input("\nPress Enter to close...")
    driver.quit()