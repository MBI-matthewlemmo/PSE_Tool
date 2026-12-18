from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import pandas as pd
import time
from datetime import datetime, timedelta
import re

# ===== CONFIGURATION =====
CHROMEDRIVER_PATH = r"C:\Users\matthew.lemmo\Downloads\chromedriver-win64\chromedriver.exe"
ECMS_URL = "https://www.ecms.penndot.pa.gov/ECMS/"
USERNAME = "mbj_matthewlemmo"
PASSWORD = "08061Clyde2016!"
PREFIX = "0201"
FILTER_DISTRICT = "06"  # Leave empty for all, or "06", "01", "02", "03", etc.
# =======================

OUTPUT_FILE = rf"C:\Users\matthew.lemmo\Downloads\ECMS_Price_History_{PREFIX}{'_' + FILTER_DISTRICT if FILTER_DISTRICT else '_ALL'}.csv"
SUMMARY_FILE = rf"C:\Users\matthew.lemmo\Downloads\ECMS_Price_Summary_{PREFIX}{'_' + FILTER_DISTRICT if FILTER_DISTRICT else '_ALL'}.csv"

TODAY = datetime.now()
THREE_YEARS_AGO = TODAY - timedelta(days=1095)

print(f"Starting ECMS extraction for prefix {PREFIX}...")
if FILTER_DISTRICT:
    print(f"District filter (on results): {FILTER_DISTRICT}")
else:
    print("District filter: NONE (all districts)")

options = webdriver.ChromeOptions()
service = Service(CHROMEDRIVER_PATH)
driver = webdriver.Chrome(service=service, options=options)

all_data = []
found_items = {}

def handle_alert():
    try:
        alert = WebDriverWait(driver, 2).until(EC.alert_is_present())
        alert.accept()
        time.sleep(1)
        return True
    except:
        return False

try:
    print("\n1. Login...")
    driver.get(ECMS_URL)
    time.sleep(2)
    driver.find_element(By.NAME, "userid").send_keys(USERNAME)
    driver.find_element(By.NAME, "password").send_keys(PASSWORD)
    driver.find_element(By.NAME, "login").click()
    time.sleep(3)
    print("   ✓ Logged in")
    handle_alert()
    
    print("\n2. Navigating to Item Price History...")
    driver.get("https://www.ecms.penndot.pa.gov/ECMS/SVITMPriceHistory?action=ShowSearch")
    time.sleep(3)
    handle_alert()
    
    # STEP 1: Discover all items by searching PREFIX ONLY
    print(f"\n3. Discovering all items in prefix {PREFIX} (searching ALL districts)...")
    print(f"   Step 1: Searching PREFIX '{PREFIX}' (NOT searching for specific item numbers yet)")
    driver.get("https://www.ecms.penndot.pa.gov/ECMS/SVITMPriceHistory?action=ShowSearch")
    time.sleep(2)
    
    pf = driver.find_element(By.NAME, "ITEM_PREFIX")
    pf.clear()
    pf.send_keys(PREFIX)
    time.sleep(0.5)
    
    # Search prefix (NO district filter during discovery, NO item number)
    sb = driver.find_element(By.XPATH, "//div[@title='Search']")
    sb.click()
    time.sleep(4)
    
    # Navigate ALL pages and extract unique items
    discovered_items = {}  # {item_code: description}
    page = 1
    
    while True:
        print(f"   Page {page}: Extracting items...")
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        table = soup.find('table', {'class': 'body'})
        
        if table:
            rows = table.find_all('tr')
            items_on_page = 0
            
            # Look for green section headers
            for row in rows:
                row_text = row.get_text().strip()
                
                # Pattern: "0201-0001 - CLEARING AND GRUBBING"
                match = re.search(rf'({PREFIX}-\d{{4}})\s*-\s*(.+?)$', row_text, re.MULTILINE)
                if match:
                    item_code = match.group(1).strip()
                    description = match.group(2).strip()
                    if item_code not in discovered_items:
                        discovered_items[item_code] = description
                        print(f"      Found: {item_code} - {description}")
                        items_on_page += 1
            
            print(f"      Items found on page: {items_on_page}")
            
            # Try to click Next button - FIXED XPATH
            try:
                next_btn = driver.find_element(By.XPATH, "//a[contains(@href, 'action=next')]")
                print(f"      Next button found, clicking...")
                next_btn.click()
                time.sleep(4)
                page += 1
                print(f"   Moving to page {page}...")
            except Exception as e:
                print(f"   ✓ Reached last page (total pages: {page})")
                break
        else:
            print(f"   No table found")
            break
    
    discovered_items_list = sorted(list(discovered_items.keys()))
    print(f"\n   ✓ Total unique items found: {len(discovered_items_list)}")
    print(f"   Items: {discovered_items_list}")
    
    # STEP 2: Search each item for detailed bid history
    print(f"\n4. Extracting bid history for each item...")
    print(f"   Step 2: For each item found, searching PREFIX + ITEM_NUMBER to get bid history")
    
    for idx, item_code in enumerate(discovered_items_list):
        print(f"\n   [{idx+1}/{len(discovered_items_list)}] {item_code}...")
        item_num = item_code.split('-')[1]
        description = discovered_items[item_code]
        
        try:
            # Navigate to search
            driver.get("https://www.ecms.penndot.pa.gov/ECMS/SVITMPriceHistory?action=ShowSearch")
            time.sleep(1.5)
            handle_alert()
            
            # Fill in search - NOW add the specific item number
            pf = driver.find_element(By.NAME, "ITEM_PREFIX")
            pf.clear()
            pf.send_keys(PREFIX)
            time.sleep(0.3)
            
            if_num = driver.find_element(By.NAME, "ITEM_NUMBER")
            if_num.clear()
            if_num.send_keys(item_num)
            time.sleep(0.3)
            
            # Apply district filter
            if FILTER_DISTRICT:
                try:
                    dist_select = Select(driver.find_element(By.NAME, "DISTRICT_LIST"))
                    dist_select.select_by_value(FILTER_DISTRICT)
                    time.sleep(0.3)
                except:
                    pass
            
            # Search
            sb = driver.find_element(By.XPATH, "//div[@title='Search']")
            sb.click()
            time.sleep(3)
            
            # Extract bid data from ALL pages
            bid_count = 0
            bid_page = 1
            
            while True:
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                table = soup.find('table', {'class': 'body'})
                
                if table:
                    rows = table.find_all('tr')[1:]
                    if not rows:
                        break
                    
                    for row in rows:
                        cells = row.find_all('td')
                        if len(cells) >= 7:
                            # Skip section header rows
                            if re.search(rf'{PREFIX}-\d{{4}}', row.get_text()):
                                continue
                            
                            price_str = cells[6].text.strip()
                            try:
                                price = float(price_str.replace('$', '').replace(',', ''))
                            except:
                                price = None
                            
                            let_date_str = cells[2].text.strip()
                            try:
                                let_date = datetime.strptime(let_date_str, "%m/%d/%Y")
                                within_3_years = let_date >= THREE_YEARS_AGO
                            except:
                                within_3_years = None
                            
                            all_data.append({
                                'Item_Code': item_code,
                                'Description': description,
                                'Project': cells[0].text.strip(),
                                'District': cells[1].text.strip(),
                                'Let_Date': let_date_str,
                                'Quantity': cells[3].text.strip(),
                                'Unit': cells[4].text.strip(),
                                'Bid_Rank': cells[5].text.strip(),
                                'Price': price_str,
                                'Price_Numeric': price,
                                'Within_3_Years': within_3_years
                            })
                            bid_count += 1
                    
                    # Try next page - FIXED XPATH
                    try:
                        next_btn = driver.find_element(By.XPATH, "//a[contains(@href, 'action=next')]")
                        next_btn.click()
                        time.sleep(2)
                        bid_page += 1
                    except:
                        break
                else:
                    break
            
            if bid_count > 0:
                print(f"      ✓ {bid_count} bids extracted")
            else:
                print(f"      ✓ No bids in selected district")
        
        except Exception as e:
            print(f"      Error: {e}")
    
    if all_data:
        # Save detailed data
        df = pd.DataFrame(all_data)
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n✅ Detailed data saved: {OUTPUT_FILE}")
        print(f"   Total records: {len(df)}")
        print(f"   Items found: {len(discovered_items_list)}")
        
        # Calculate summary
        print("\n" + "="*80)
        print("PRICE ANALYSIS SUMMARY")
        print("="*80)
        
        summary_data = []
        for item_code in sorted(df['Item_Code'].unique()):
            item_df = df[df['Item_Code'] == item_code]
            prices = item_df['Price_Numeric'].dropna()
            
            if len(prices) > 0:
                avg_price = prices.mean()
                bid_count = len(prices)
                within_3yr = item_df['Within_3_Years'].sum()
                description = discovered_items.get(item_code, "")
                
                print(f"\n{item_code}: {description}")
                print(f"  Total Bids: {bid_count} | Within 3 Years: {within_3yr}")
                print(f"  Average Cost: ${avg_price:,.1f} | Recommended: ${avg_price:,.1f}")
                
                summary_data.append({
                    'Item_Code': item_code,
                    'Description': description,
                    'Total_Bids': bid_count,
                    'Bids_3Yr': within_3yr,
                    'Avg_Cost': round(avg_price, 1),
                    'Recommended': round(avg_price, 1)
                })
        
        # Save summary
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_csv(SUMMARY_FILE, index=False)
        print(f"\n✅ Summary saved: {SUMMARY_FILE}")
        print("\n" + "="*80)
        print(summary_df.to_string(index=False))
    else:
        print("\n⚠️ No data found")

except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()

finally:
    input("\nPress Enter to close...")
    driver.quit()