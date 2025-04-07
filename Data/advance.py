from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os
import shutil
import pandas as pd
import re

# === CONFIGURATION ===
download_dir = r"C:\Users\Pradyumn\Documents\internship"
os.makedirs(download_dir, exist_ok=True)

# === SETUP EDGE WEBDRIVER ===
options = webdriver.EdgeOptions()
options.add_argument('--disable-gpu')
options.add_argument('--window-size=1920,1080')
options.add_argument('--start-maximized')
options.add_experimental_option("prefs", {
    "download.default_directory": download_dir,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True
})

driver = webdriver.Edge(options=options)
wait = WebDriverWait(driver, 60)

# === EXTRACT METADATA FROM EXCEL ===
def extract_state_rto_from_excel(file_path):
    try:
        header_df = pd.read_excel(file_path, header=None, nrows=5)
        a1_value = str(header_df.iloc[0, 0]) if header_df.shape[0] > 0 else ""

        state = re.search(r',\s*(.*?)\s*\(', a1_value).group(1)
        rto_name = re.search(r'of\s*(.*?)\s*-', a1_value).group(1).strip()

        return {
            'State': state,
            'RTO_Name': rto_name
        }
    except Exception as e:
        print(f"❌ Failed to extract metadata from {file_path}: {e}")
        return {}

# === GET LATEST DOWNLOADED FILE ===
def get_latest_downloaded_file(folder):
    files = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".xlsx")]
    return max(files, key=os.path.getctime) if files else None

# === CHECK LATEST FILE FOR RESUME METADATA ===
latest_file = get_latest_downloaded_file(download_dir)
last_meta = extract_state_rto_from_excel(latest_file) if latest_file else {}
if last_meta:
    print("📌 Last downloaded metadata:", last_meta)
else:
    print("ℹ️ No metadata found from last file.")

# === LOAD VAHAN DASHBOARD ===
attempts = 0
while attempts < 5:
    try:
        driver.get("https://vahan.parivahan.gov.in/vahan4dashboard/vahan/view/reportview.xhtml")
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        break
    except Exception:
        print(f"Attempt {attempts+1}: Server error or page not loaded. Retrying...")
        attempts += 1
        time.sleep(10)

if attempts == 5:
    print("Server is unavailable after multiple retries. Exiting script.")
    driver.quit()
    exit()

# === SCROLL TO BOTTOM ===
time.sleep(5)
driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

# === DROPDOWN HANDLER ===
def select_dropdown(dropdown_id, item_text):
    dropdown = wait.until(EC.element_to_be_clickable((By.ID, f"{dropdown_id}_label")))
    driver.execute_script("arguments[0].click();", dropdown)
    time.sleep(1)
    items_xpath = f"//ul[@id='{dropdown_id}_items']/li"
    items = wait.until(EC.presence_of_all_elements_located((By.XPATH, items_xpath)))
    for item in items:
        if item_text.strip() == item.text.strip():
            driver.execute_script("arguments[0].click();", item)
            break
    time.sleep(1)

# === SET REPORT PARAMETERS ===
select_dropdown("yaxisVar", "Maker")
time.sleep(5)
select_dropdown("xaxisVar", "Vehicle Class")
select_dropdown("selectedYearType", "Calendar Year")
select_dropdown("selectedYear", "2025")

# === LOOP STATES & RTOS ===
skip = True if last_meta else False

state_index = 0
while True:
    try:
        state_dropdown = wait.until(EC.element_to_be_clickable((By.ID, "j_idt43_label")))
        driver.execute_script("arguments[0].click();", state_dropdown)
        time.sleep(1)
        state_items = driver.find_elements(By.XPATH, "//ul[@id='j_idt43_items']/li[position()>1]")
        if state_index >= len(state_items):
            break

        state_item = state_items[state_index]
        state_name = state_item.text.strip()
        driver.execute_script("arguments[0].click();", state_item)
        time.sleep(3)

        rto_dropdown = wait.until(EC.element_to_be_clickable((By.ID, "selectedRto_label")))
        driver.execute_script("arguments[0].click();", rto_dropdown)
        time.sleep(2)
        rto_items = driver.find_elements(By.XPATH, "//ul[@id='selectedRto_items']/li[position()>1]")

        for rto_index in range(len(rto_items)):
            rto_dropdown = wait.until(EC.element_to_be_clickable((By.ID, "selectedRto_label")))
            driver.execute_script("arguments[0].click();", rto_dropdown)
            time.sleep(1)
            rto_items = driver.find_elements(By.XPATH, "//ul[@id='selectedRto_items']/li[position()>1]")
            rto_item = rto_items[rto_index]
            rto_name = rto_item.text.strip()

            if skip:
                if last_meta['State'] == state_name and last_meta['RTO_Name'] == rto_name:
                    skip = False
                continue

            driver.execute_script("arguments[0].click();", rto_item)
            time.sleep(2)

            refresh_button = wait.until(EC.element_to_be_clickable((By.ID, "j_idt75")))
            driver.execute_script("arguments[0].click();", refresh_button)
            time.sleep(5)

            try:
                driver.find_element(By.XPATH, "//tr[@class='ui-widget-content ui-datatable-empty-message']/td[contains(text(), 'No records found.')]")
                print(f"⚠️ No data available for {rto_name}. Skipping...")
                continue
            except:
                pass

            try:
                month_dropdown = wait.until(EC.element_to_be_clickable((By.ID, "groupingTable:selectMonth_label")))
                driver.execute_script("arguments[0].click();", month_dropdown)
                time.sleep(2)
                month_options = driver.find_elements(By.XPATH, "//ul[@id='groupingTable:selectMonth_items']/li[position()>1]")
                if month_options:
                    last_month_option = month_options[-1]
                    last_month_name = last_month_option.text
                    driver.execute_script("arguments[0].click();", last_month_option)
                    print(f"✅ Selected month ({last_month_name}) for {state_name} - {rto_name}")
                    time.sleep(3)
                else:
                    print(f"⚠️ No month options for {state_name} - {rto_name}")
                    continue
            except Exception as e:
                print(f"❌ Month selection error: {e}")
                continue

            try:
                download_button = wait.until(EC.element_to_be_clickable((By.ID, "groupingTable:j_idt90")))
                driver.execute_script("arguments[0].click();", download_button)
                print(f"⬇️ Downloaded report for {state_name} - {rto_name}")
            except Exception as e:
                print(f"❌ Download error for {state_name} - {rto_name}: {e}")

            # Update resume metadata immediately after each successful download
            latest_file = get_latest_downloaded_file(download_dir)
            last_meta = extract_state_rto_from_excel(latest_file) if latest_file else last_meta

        state_index += 1
    except Exception as e:
        print(f"⚠️ State loop exception: {e}")
        break

# === CLOSE BROWSER ===
driver.quit()
print("✅ Script completed successfully!")