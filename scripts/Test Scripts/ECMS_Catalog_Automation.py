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
PASSWORD = "08061Clyde2016!"  # ← CHANGE THIS
ITEMS_OUTPUT_FILE = r"C:\Users\matthew.lemmo\Downloads\ECMS_ALL_Items.csv"
PRICE_ANALYSIS_FILE = r"C:\Users\matthew.lemmo\Downloads\ECMS_ALL_Price_Analysis.csv"
DETAILED_OUTPUT_FILE = r"C:\Users\matthew.lemmo\Downloads\ECMS_DETAILED_REPORT.txt"
DEBUG_DIR = r"C:\Users\matthew.lemmo\Downloads\DEBUG_ECMS"
FILTER_DISTRICT = "06"

os.makedirs(DEBUG_DIR, exist_ok=True)

options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_argument("--disable-notifications")
service = Service(CHROMEDRIVER_PATH)
driver = webdriver.Chrome(service=service, options=options)
wait = WebDriverWait(driver, 10)

# TIMING VARIABLES
start_time = datetime.now()
items_processed = 0
items_total_estimate = 0

def clean_text(text):
    if not text:
        return ''
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def get_eta():
    """Calculate ETA based on progress"""
    global items_processed, items_total_estimate, start_time
    if items_processed == 0:
        return "Calculating..."

    elapsed = (datetime.now() - start_time).total_seconds()
    rate = items_processed / elapsed  # items per second
    remaining = items_total_estimate - items_processed

    if rate > 0:
        seconds_left = remaining / rate
        eta_time = datetime.now() + timedelta(seconds=seconds_left)
        hours_left = seconds_left / 3600
        return f"{hours_left:.1f}h ({eta_time.strftime('%H:%M')})"
    return "Calculating..."

def save_debug_page(page_name, soup):
    """Save complete debug info"""
    try:
        with open(f"{DEBUG_DIR}/{page_name}_DEBUG.txt", 'w', encoding='utf-8') as f:
            f.write(f"PAGE: {page_name}\n")
            f.write("="*80 + "\n\n")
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

                if inp.name == 'select':
                    options_list = inp.find_all('option')
                    f.write(f"  Options: {len(options_list)}\n")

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
    except Exception as e:
        print(f"  Debug save error: {e}")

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
        time.sleep(0.5)
    except:
        pass

def discover_prefixes():
    """Discover all available prefixes from ALL pages using pagination info"""
    print("\n[DISCOVERY] Finding all available prefixes...")

    try:
        # Navigate to Master Items
        cp_tab = driver.find_element(By.LINK_TEXT, "Construction Projects")
        cp_tab.click()
        time.sleep(1.5)

        resources = driver.find_element(By.XPATH, "//a[contains(text(), 'Resources')]")
        ActionChains(driver).move_to_element(resources).perform()
        time.sleep(1.5)

        master_items = driver.find_element(By.LINK_TEXT, "Master Items")
        master_items.click()
        time.sleep(3)

        # Advanced Search
        advanced_link = driver.find_element(By.LINK_TEXT, "Advanced Search")
        advanced_link.click()
        time.sleep(2)

        # Open Prefix Lookup
        lookup_btn = driver.find_element(By.XPATH, "//img[@alt='Find Item Prefix']")
        lookup_btn.click()
        time.sleep(3)

        soup = BeautifulSoup(driver.page_source, 'html.parser')
        save_debug_page("00_PREFIX_DISCOVERY_PAGE_1", soup)

        # Extract all prefixes
        all_prefixes = set()
        page_num = 1

        while True:
            print(f"\n  Processing page {page_num}...")
            
            # Extract prefixes from current page
            all_tds = soup.find_all('td')
            page_prefixes = 0

            for td in all_tds:
                prefix_text = clean_text(td.text).strip()
                if prefix_text and len(prefix_text) == 4 and prefix_text.isdigit():
                    all_prefixes.add(prefix_text)
                    page_prefixes += 1

            print(f"    Found {page_prefixes} prefixes on page {page_num}")
            print(f"    Total so far: {len(all_prefixes)}")

            # Check pagination info
            paging_td = soup.find('td', class_='paging center middle')
            if paging_td:
                paging_text = clean_text(paging_td.get_text())
                print(f"    Pagination info: {paging_text}")
                
                # Extract "Page X of Y"
                match = re.search(r'Page (\d+) of (\d+)', paging_text)
                if match:
                    current_page = int(match.group(1))
                    total_pages = int(match.group(2))
                    
                    print(f"    Pages: {current_page}/{total_pages}")

                    # Check if there's a next page
                    if current_page < total_pages:
                        # Look for next page button
                        next_btn = soup.find('img', src=re.compile(r'i_next_page'))
                        if next_btn:
                            # Find the parent link/clickable element
                            parent = next_btn.find_parent('a')
                            if parent:
                                href = parent.get('href')
                                if href:
                                    print(f"    Clicking next page button...")
                                    driver.get(urljoin(driver.current_url, href))
                                    time.sleep(2)
                                    soup = BeautifulSoup(driver.page_source, 'html.parser')
                                    save_debug_page(f"00_PREFIX_DISCOVERY_PAGE_{page_num+1}", soup)
                                    page_num += 1
                                    continue
                            else:
                                # Try clicking via onclick
                                onclick = next_btn.get('onmousedown') or next_btn.get('onclick')
                                if onclick:
                                    print(f"    Found next button with onclick, clicking...")
                                    next_element = driver.find_element(By.XPATH, "//img[@src='images/i_next_page.gif']/..")
                                    next_element.click()
                                    time.sleep(2)
                                    soup = BeautifulSoup(driver.page_source, 'html.parser')
                                    save_debug_page(f"00_PREFIX_DISCOVERY_PAGE_{page_num+1}", soup)
                                    page_num += 1
                                    continue

                    print(f"    No more pages")
                    break
                else:
                    print(f"    Could not parse pagination info")
                    break
            else:
                print(f"    No pagination info found, assuming last page")
                break

        all_prefixes = sorted(list(all_prefixes))
        print(f"\n  ✓ Discovered {len(all_prefixes)} total prefixes across {page_num} pages")
        print(f"\n  Prefixes found: {all_prefixes}")

        return all_prefixes

    except Exception as e:
        print(f"  ❌ Error discovering prefixes: {str(e)}")
        import traceback
        traceback.print_exc()
        return []

try:
    print("="*80)
    print("ECMS COMPLETE CATALOG - ALL PREFIXES & ITEMS (OPTIMIZED)")
    print("="*80)

    print("\n[1] LOGIN")
    driver.get(ECMS_URL)
    time.sleep(1.5)
    
    try:
        driver.find_element(By.NAME, "userid").send_keys(USERNAME)
        driver.find_element(By.NAME, "password").send_keys(PASSWORD)
        driver.find_element(By.NAME, "login").click()
        time.sleep(2)
        handle_alert()
        print("  ✓ Logged in")
    except Exception as e:
        print(f"  ❌ Login failed: {e}")
        driver.quit()
        exit()

    # DISCOVER ALL PREFIXES
    all_prefixes = discover_prefixes()

    if not all_prefixes:
        print("❌ No prefixes found. Exiting.")
        driver.quit()
        exit()

    all_items_list = []
    all_price_analysis = []
    detailed_report = []

    # PROCESS EACH PREFIX
    for prefix_idx, test_prefix in enumerate(all_prefixes):
        print(f"\n{'='*80}")
        print(f"[{prefix_idx+1}/{len(all_prefixes)}] PREFIX: {test_prefix} | ETA: {get_eta()}")
        print(f"{'='*80}")

        try:
            print("\n[2] NAVIGATE TO MASTER ITEMS")
            cp_tab = wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "Construction Projects")))
            cp_tab.click()
            time.sleep(1.5)

            resources = wait.until(EC.presence_of_element_located((By.XPATH, "//a[contains(text(), 'Resources')]")))
            ActionChains(driver).move_to_element(resources).perform()
            time.sleep(1.5)

            master_items = wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "Master Items")))
            master_items.click()
            time.sleep(2.5)
            print("  ✓ Master Items loaded")

            print("\n[3] ADVANCED SEARCH")
            advanced_link = wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "Advanced Search")))
            advanced_link.click()
            time.sleep(2)

            print("\n[4] PREFIX LOOKUP")
            lookup_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//img[@alt='Find Item Prefix']")))
            lookup_btn.click()
            time.sleep(2.5)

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
                                try:
                                    button_element = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
                                    button_element.click()
                                    time.sleep(2.5)
                                    found_prefix = True
                                    break
                                except:
                                    pass
                    break

            if not found_prefix:
                print(f"  ⚠️ Prefix {test_prefix} not found")
                continue

            print("  ✓ Prefix selected")

            print("\n[6] SEARCH")
            try:
                search_btn = wait.until(EC.element_to_be_clickable((By.ID, "buttonBar2_Link")))
                search_btn.click()
                time.sleep(3)
            except:
                print("  ⚠️ Search button not found, trying alternative...")
                continue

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
                print(f"\n  ✓ Added {len(items_list)} items")
                items_total_estimate += len(items_list)

            # EXTRACT PRICE HISTORY FOR EACH ITEM
            print(f"\n[8] EXTRACT PRICE HISTORY")

            for item_idx, item in enumerate(items_list):
                item_code = item['Item_Code']
                item_prefix = item['Prefix']

                print(f"  [{item_idx+1}/{len(items_list)}] {item_code}...", end="", flush=True)
                items_processed += 1

                try:
                    # Navigate to price history
                    driver.get("https://www.ecms.penndot.pa.gov/ECMS/SVITMPriceHistory?action=ShowSearch")
                    time.sleep(2)
                    handle_alert()

                    soup = BeautifulSoup(driver.page_source, 'html.parser')
                    save_debug_page(f"ITEM_{item_code}", soup)

                    # Clear form
                    try:
                        prefix_input = driver.find_element(By.NAME, "ITEM_PREFIX")
                        prefix_input.clear()
                        prefix_input.send_keys(Keys.CONTROL + "a")
                        prefix_input.send_keys(Keys.DELETE)
                        time.sleep(0.2)

                        item_num_input = driver.find_element(By.NAME, "ITEM_NUMBER")
                        item_num_input.clear()
                        item_num_input.send_keys(Keys.CONTROL + "a")
                        item_num_input.send_keys(Keys.DELETE)
                        time.sleep(0.2)

                        try:
                            district_select = Select(driver.find_element(By.NAME, "DISTRICT_LIST"))
                            district_select.select_by_index(0)
                            time.sleep(0.2)
                        except:
                            pass
                    except:
                        pass

                    # Fill form
                    prefix_input = driver.find_element(By.NAME, "ITEM_PREFIX")
                    prefix_input.send_keys(item_prefix)
                    time.sleep(0.3)

                    item_number = item_code.split('-')[1]
                    item_num_input = driver.find_element(By.NAME, "ITEM_NUMBER")
                    item_num_input.send_keys(item_number)
                    time.sleep(0.3)

                    # Select district
                    try:
                        district_select = Select(driver.find_element(By.NAME, "DISTRICT_LIST"))
                        district_select.select_by_value(FILTER_DISTRICT)
                        time.sleep(0.3)
                    except:
                        pass

                    time.sleep(1)

                    # Search
                    try:
                        search_btn = driver.find_element(By.XPATH, "//img[@src='images/i_search.gif']/..")
                        search_btn.click()
                    except:
                        try:
                            search_btn = driver.find_element(By.XPATH, "//input[@value='Search']")
                            search_btn.click()
                        except:
                            print(" ❌")
                            continue
                    
                    time.sleep(3)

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
                                used_records = records_3yr_clean
                            else:
                                avg_price = 0
                                stddev = 0
                                data_source = '3 Years (All outliers)'
                                count = 0
                                used_records = []
                        elif prices_5yr:
                            prices_5yr_clean, records_5yr_clean = remove_outliers(prices_5yr, records_5yr)

                            if prices_5yr_clean:
                                avg_price = sum(prices_5yr_clean) / len(prices_5yr_clean)
                                stddev = statistics.stdev(prices_5yr_clean) if len(prices_5yr_clean) > 1 else 0
                                data_source = '5 Years'
                                count = len(prices_5yr_clean)
                                used_records = records_5yr_clean
                            else:
                                avg_price = 0
                                stddev = 0
                                data_source = '5 Years (All outliers)'
                                count = 0
                                used_records = []
                        else:
                            avg_price = 0
                            stddev = 0
                            data_source = 'Insufficient Data'
                            count = 0
                            used_records = []

                        all_price_analysis.append({
                            'Item_Code': item_code,
                            'Total_Records': len(price_records),
                            'Records_Used': count,
                            'Avg_Price': round(avg_price, 2),
                            'StdDev': round(stddev, 2),
                            'Data_Source': data_source
                        })

                        # Store detailed report
                        detailed_report.append({
                            'item_code': item_code,
                            'description': item['Description'],
                            'avg_price': avg_price,
                            'stddev': stddev,
                            'records_used': count,
                            'total_records': len(price_records),
                            'data_source': data_source,
                            'price_records': used_records
                        })

                        print(f" ✓ ${avg_price:.2f}")
                    else:
                        print(" ⚠️")
                        all_price_analysis.append({
                            'Item_Code': item_code,
                            'Total_Records': 0,
                            'Records_Used': 0,
                            'Avg_Price': 0,
                            'StdDev': 0,
                            'Data_Source': 'No Data'
                        })

                except Exception as e:
                    print(f" ❌ ({str(e)[:20]})")
                    all_price_analysis.append({
                        'Item_Code': item_code,
                        'Total_Records': 0,
                        'Records_Used': 0,
                        'Avg_Price': 0,
                        'StdDev': 0,
                        'Data_Source': f'Error'
                    })

        except Exception as e:
            print(f"  ❌ Error: {str(e)[:50]}")
            continue

    # FINAL SAVE & REPORT
    print(f"\n{'='*80}")
    print(f"✅ PROCESSING COMPLETE")
    print(f"{'='*80}\n")

    # Save CSV files
    if all_items_list:
        items_df = pd.DataFrame(all_items_list)
        items_df = items_df.drop_duplicates(subset=['Item_Code'])
        items_df.to_csv(ITEMS_OUTPUT_FILE, index=False)
        print(f"✓ Saved {len(items_df)} unique items to {ITEMS_OUTPUT_FILE}")
    else:
        print("⚠️ No items to save")

    if all_price_analysis:
        analysis_df = pd.DataFrame(all_price_analysis)
        analysis_df = analysis_df.drop_duplicates(subset=['Item_Code'])
        analysis_df.to_csv(PRICE_ANALYSIS_FILE, index=False)
        print(f"✓ Saved {len(analysis_df)} price analyses to {PRICE_ANALYSIS_FILE}")
    else:
        print("⚠️ No price analysis to save")

    # Generate detailed formatted report
    if detailed_report:
        print(f"✓ Generating detailed report...")
        with open(DETAILED_OUTPUT_FILE, 'w', encoding='utf-8') as f:
            f.write("="*110 + "\n")
            f.write("ECMS PRICE HISTORY DETAILED REPORT\n")
            f.write("="*110 + "\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total Items Analyzed: {len(detailed_report)}\n")
            f.write("="*110 + "\n\n")

            for idx, item in enumerate(detailed_report, 1):
                f.write(f"\n[{idx}] {item['item_code']} - {item['data_source']}\n")
                f.write(f"  Description: {item['description']}\n")
                f.write(f"  Average Price: ${item['avg_price']:,.2f}\n")
                f.write(f"  Standard Deviation: ${item['stddev']:,.2f}\n")
                f.write(f"  Records Used: {item['records_used']} of {item['total_records']}\n")
                f.write(f"  {'-'*106}\n")

                if item['price_records']:
                    f.write(f"  {'Project':<15} {'District':<10} {'Date':<12} {'Qty':<8} {'UOM':<8} {'Bid Rank':<10} {'Unit Price':<15}\n")
                    f.write(f"  {'-'*106}\n")

                    for record in item['price_records']:
                        f.write(f"  {record['Project']:<15} {record['District']:<10} {record['Entry_Date']:<12} {record['Quantity']:<8} {record['Unit_of_Measure']:<8} {record['Bid_Rank']:<10} ${record['Unit_Price']:>13,.2f}\n")
                else:
                    f.write(f"  No valid records after filtering\n")

                f.write("\n")

        print(f"✓ Saved detailed report to {DETAILED_OUTPUT_FILE}")
    else:
        print("⚠️ No detailed report generated")

    if all_items_list:
        print(f"\n📊 Summary:")
        print(f"  Total Prefixes: {len(all_prefixes)}")
        print(f"  Total Items: {len(items_df)}")
        print(f"  Total with Price Data: {len(analysis_df[analysis_df['Avg_Price'] > 0])}")
        print(f"  Processing Time: {(datetime.now() - start_time).total_seconds()/3600:.1f} hours")

except Exception as e:
    print(f"\n❌ Critical Error: {str(e)}")
    import traceback
    traceback.print_exc()

finally:
    print("\n" + "="*80)
    input("Press Enter to close browser...")
    driver.quit()