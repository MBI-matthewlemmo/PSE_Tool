from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from bs4 import BeautifulSoup
import pandas as pd
import time

# ===== CONFIGURATION =====
CHROMEDRIVER_PATH = r"C:\Users\matthew.lemmo\Downloads\chromedriver-win64\chromedriver.exe"
ECMS_URL = "https://www.ecms.penndot.pa.gov/ECMS/"
USERNAME = "mbj_matthewlemmo"
PASSWORD = "08061Clyde2016!"
KNOWLEDGE_BASE_FILE = r"C:\Users\matthew.lemmo\Downloads\ECMS_Prefix_Knowledge_Base.csv"
# =======================

print("="*80)
print("DISCOVERING ALL ITEM PREFIXES FROM MASTER ITEMS")
print("="*80)

options = webdriver.ChromeOptions()
service = Service(CHROMEDRIVER_PATH)
driver = webdriver.Chrome(service=service, options=options)

all_prefixes = {}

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
    
    print("\n2. Navigating to Master Items...")
    
    # Click Construction Projects tab
    cp_tab = driver.find_element(By.LINK_TEXT, "Construction Projects")
    cp_tab.click()
    time.sleep(2)
    
    # Hover over Resources
    resources = driver.find_element(By.XPATH, "//a[contains(text(), 'Resources')]")
    ActionChains(driver).move_to_element(resources).perform()
    time.sleep(2)
    
    # Click Master Items
    master_items = driver.find_element(By.LINK_TEXT, "Master Items")
    master_items.click()
    time.sleep(4)
    handle_alert()
    
    print("   ✓ Master Items Portal loaded")
    
    print("\n3. Clicking Advanced Search...")
    
    # Click Advanced Search
    advanced_link = driver.find_element(By.LINK_TEXT, "Advanced Search")
    advanced_link.click()
    time.sleep(3)
    
    print("   ✓ Advanced Search opened")
    
    print("\n4. Clicking magnifying glass to open prefix lookup...")
    
    # Click the magnifying glass button to open prefix lookup
    lookup_btn = driver.find_element(By.XPATH, "//img[@alt='Find Item Prefix']")
    lookup_btn.click()
    time.sleep(4)
    
    print("   ✓ Prefix lookup opened")
    
    # Navigate all pages and extract prefixes
    page = 1
    debug_printed = False
    
    while True:
        print(f"\n   Page {page}:")
        time.sleep(2)
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        
        prefixes_on_page = 0
        
        # Find largest table
        largest_table = None
        largest_size = 0
        for table in soup.find_all('table'):
            rows = table.find_all('tr')
            if len(rows) > largest_size:
                largest_size = len(rows)
                largest_table = table
        
        if largest_table and largest_size > 50:
            rows = largest_table.find_all('tr')
            
            # Debug: print first row structure
            if not debug_printed and len(rows) > 1:
                print("      DEBUG - Sample row structure:")
                sample_row = rows[2]
                cells = sample_row.find_all('td')
                print(f"      Total cells: {len(cells)}")
                for i, cell in enumerate(cells[:5]):
                    cell_text = cell.text.strip()[:50]
                    print(f"      Cell[{i}]: {cell_text}")
                debug_printed = True
            
            # Parse rows (skip header)
            for row in rows[1:]:
                cells = row.find_all('td')
                if len(cells) >= 3:
                    # Try different cell combinations to find code and description
                    prefix_code = cells[1].text.strip()
                    
                    # Description might be in cells[0], [2], or [3]
                    description = ""
                    if len(cells) > 2:
                        desc_candidate = cells[2].text.strip()
                        if desc_candidate and not desc_candidate.isdigit():
                            description = desc_candidate
                    
                    if not description and len(cells) > 0:
                        desc_candidate = cells[0].text.strip()
                        if desc_candidate and not desc_candidate.isdigit() and len(desc_candidate) > 3:
                            description = desc_candidate
                    
                    if prefix_code and len(prefix_code) == 4 and prefix_code.isdigit():
                        if prefix_code not in all_prefixes:
                            all_prefixes[prefix_code] = description
                            print(f"      ✓ {prefix_code} - {description}")
                            prefixes_on_page += 1
        
        print(f"      Found: {prefixes_on_page} new prefixes on page {page}")
        
        # Next page
        try:
            next_btn = driver.find_element(By.XPATH, "//a[contains(@href, 'action=next')]")
            next_btn.click()
            time.sleep(3)
            page += 1
        except:
            print(f"\n   ✓ Last page reached (total: {page} pages)")
            break
    
    # Save
    if all_prefixes:
        prefixes_list = sorted(list(all_prefixes.keys()))
        
        print(f"\n" + "="*80)
        print(f"✅ COMPLETE - FOUND {len(prefixes_list)} PREFIXES WITH DESCRIPTIONS")
        print(f"="*80 + "\n")
        
        for prefix in prefixes_list[:10]:  # Show first 10
            print(f"   {prefix} - {all_prefixes[prefix]}")
        print(f"   ... ({len(prefixes_list) - 10} more)\n")
        
        df = pd.DataFrame([
            {'Prefix': p, 'Description': all_prefixes[p]} 
            for p in prefixes_list
        ])
        df.to_csv(KNOWLEDGE_BASE_FILE, index=False)
        
        print(f"✅ Knowledge base saved: {KNOWLEDGE_BASE_FILE}")
        print(f"   Total prefixes: {len(prefixes_list)}")
        if prefixes_list:
            print(f"   Range: {prefixes_list[0]} to {prefixes_list[-1]}")
    else:
        print("\n⚠️ No prefixes found")

except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()

finally:
    input("\nPress Enter to close...")
    driver.quit()