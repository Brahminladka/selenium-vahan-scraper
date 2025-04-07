# vahan_scraper.py

import os
import time
import json
import logging
#import chromedriver_autoinstaller
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Setup logging
logging.basicConfig(filename='scraper.log', level=logging.INFO, format='%(asctime)s - %(message)s')
print = logging.info

# Directories and files
download_dir = os.path.join(os.getcwd(), "Data")
progress_file = os.path.join(os.getcwd(), "progress.json")
os.makedirs(download_dir, exist_ok=True)

# Load or create progress
if os.path.exists(progress_file):
    with open(progress_file, "r") as f:
        progress = json.load(f)
else:
    progress = {}

# Auto-install ChromeDriver
#chromedriver_autoinstaller.install()

# Setup WebDriver options
options = webdriver.ChromeOptions()
options.add_argument('--headless')
options.add_argument('--disable-gpu')
options.add_argument('--window-size=1920,1080')
prefs = {"download.default_directory": download_dir}
options.add_experimental_option("prefs", prefs)

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 60)

# Open Vahan Dashboard
url = "https://vahan.parivahan.gov.in/vahan4dashboard/vahan/view/reportview.xhtml"
for attempt in range(5):
    try:
        driver.get(url)
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        break
    except Exception:
        print(f"Attempt {attempt+1}: Server error. Retrying...")
        time.sleep(10)
else:
    print("Failed to load the site after multiple retries.")
    driver.quit()
    exit()

time.sleep(5)
driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

# Select filters
driver.find_element(By.ID, "yaxisVar_label").click()
time.sleep(1)
driver.find_elements(By.XPATH, "//ul[@id='yaxisVar_items']/li")[-2].click()
time.sleep(2)

driver.find_element(By.ID, "xaxisVar_label").click()
time.sleep(1)
for item in driver.find_elements(By.XPATH, "//ul[@id='xaxisVar_items']/li"):
    if "Vehicle Class" in item.text:
        item.click()
        break
time.sleep(2)

driver.find_element(By.ID, "selectedYearType_label").click()
time.sleep(1)
for item in driver.find_elements(By.XPATH, "//ul[@id='selectedYearType_items']/li"):
    if "Calendar Year" in item.text:
        item.click()
        break

driver.find_element(By.ID, "selectedYear_label").click()
time.sleep(1)
for item in driver.find_elements(By.XPATH, "//ul[@id='selectedYear_items']/li"):
    if "2024" in item.text:
        item.click()
        break
time.sleep(2)

# Loop through states and RTOs
driver.find_element(By.ID, "j_idt35_label").click()
time.sleep(1)
states = driver.find_elements(By.XPATH, "//ul[@id='j_idt35_items']/li")[1:]

for state_index in range(len(states)):
    states = driver.find_elements(By.XPATH, "//ul[@id='j_idt35_items']/li")[1:]
    state = states[state_index]
    state_name = state.text.strip()
    print(f"🟡 State: {state_name}")
    state.click()
    time.sleep(5)

    driver.find_element(By.ID, "selectedRto_label").click()
    time.sleep(1)
    rtos = driver.find_elements(By.XPATH, "//ul[@id='selectedRto_items']/li")[1:]

    for rto_index in range(len(rtos)):
        rtos = driver.find_elements(By.XPATH, "//ul[@id='selectedRto_items']/li")[1:]
        rto = rtos[rto_index]
        rto_name = rto.text.strip()
        print(f"🔵 RTO: {rto_name}")
        rto.click()
        time.sleep(2)

        driver.find_element(By.ID, "j_idt65").click()  # Refresh
        time.sleep(5)

        try:
            driver.find_element(By.XPATH, "//tr[@class='ui-widget-content ui-datatable-empty-message']/td[contains(text(), 'No records found.')]")
            print(f"⚠️ No data for {state_name} - {rto_name}")
            continue
        except:
            pass

        month_dropdown = wait.until(EC.element_to_be_clickable((By.ID, "groupingTable:selectMonth_label")))
        month_dropdown.click()
        time.sleep(2)

        month_options = driver.find_elements(By.XPATH, "//select[@id='groupingTable:selectMonth_input']/option")[1:]

        for month in month_options:
            month_value = month.get_attribute("value")
            month_name = month.text.strip()

            combo_key = f"{state_name} | {rto_name} | {month_name}"
            if combo_key in progress:
                print(f"⏭️ Skipping (already done): {combo_key}")
                continue

            driver.execute_script(f"document.querySelector('#groupingTable\\:selectMonth_input').value = '{month_value}';")
            driver.execute_script("document.querySelector('#groupingTable\\:selectMonth_input').dispatchEvent(new Event('change', {bubbles: true}));")
            print(f"📅 Month: {month_name}")
            time.sleep(3)

            try:
                driver.find_element(By.ID, "groupingTable:j_idt79").click()
                time.sleep(5)

                # Save downloaded files (just print for now)
                for file_name in os.listdir(download_dir):
                    if file_name.endswith((".csv", ".xlsx")):
                        print(f"📂 Saved: {file_name}")

                # Save progress
                progress[combo_key] = True
                with open(progress_file, "w") as f:
                    json.dump(progress, f, indent=2)

            except Exception as e:
                print(f"❌ Failed for {combo_key}: {e}")

driver.quit()
print("✅ Scraping finished.")
