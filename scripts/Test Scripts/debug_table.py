from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from bs4 import BeautifulSoup
import time

CHROMEDRIVER_PATH = r"C:\Users\matthew.lemmo\Downloads\chromedriver-win64\chromedriver.exe"
ECMS_URL = "https://www.ecms.penndot.pa.gov/ECMS/"
USERNAME = "mbj_matthewlemmo"
PASSWORD = "08061Clyde2016!"

options = webdriver.ChromeOptions()
service = Service(CHROMEDRIVER_PATH)
driver = webdriver.Chrome(service=service, options=options)

def handle_alert():
    try:
        alert = WebDriverWait(driver, 2).until(EC.alert_is_present())
        alert.accept()
        time.sleep(1)
        return True
    except:
        return False

try:
    print("Login...")
    driver.get(ECMS_URL)
    time.sleep(2)
    driver.find_element(By.NAME, "userid").send_keys(USERNAME)
    driver.find_element(By.NAME, "password").send_keys(PASSWORD)
    driver.find_element(By.NAME, "login").click()
    time.sleep(3)
    
    # Dismiss alert
    print("Dismissing alert...")
    handle_alert()
    
    print("Navigate to Master Items...")
    cp_tab = driver.find_element(By.LINK_TEXT, "Construction Projects")
    cp_tab.click()
    time.sleep(2)
    
    resources = driver.find_element(By.XPATH, "//a[contains(text(), 'Resources')]")
    ActionChains(driver).move_to_element(resources).perform()
    time.sleep(2)
    
    master_items = driver.find_element(By.LINK_TEXT, "Master Items")
    master_items.click()
    time.sleep(4)
    
    advanced_link = driver.find_element(By.LINK_TEXT, "Advanced Search")
    advanced_link.click()
    time.sleep(3)
    
    lookup_btn = driver.find_element(By.XPATH, "//img[@alt='Find Item Prefix']")
    lookup_btn.click()
    time.sleep(4)
    
    print("\nDEBUG: Looking for 0201 in table...\n")
    soup = BeautifulSoup(driver.page_source, 'html.parser')
    
    # Find largest table
    largest_table = None
    largest_size = 0
    for table in soup.find_all('table'):
        rows = table.find_all('tr')
        if len(rows) > largest_size:
            largest_size = len(rows)
            largest_table = table
    
    if largest_table:
        rows = largest_table.find_all('tr')
        print(f"Largest table: {len(rows)} rows\n")
        
        # Look for any row with 0201
        for i, row in enumerate(rows):
            row_text = row.get_text()
            if '0201' in row_text:
                print(f"✓ FOUND 0201 in Row {i}!")
                cells = row.find_all('td')
                print(f"  Total cells in row: {len(cells)}\n")
                
                # Print all cells
                for j, cell in enumerate(cells[:20]):
                    text = cell.text.strip()[:80]
                    if text:
                        print(f"    Cell[{j}]: {text}")
                
                # Check for Add button
                add_link = row.find('a', href=lambda x: x and 'addReturn' in x)
                if add_link:
                    print(f"\n  ✓ Add button: {add_link.get('href')}")
                
                break

finally:
    input("\nPress Enter...")
    driver.quit()