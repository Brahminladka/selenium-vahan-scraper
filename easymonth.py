from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os
import shutil

# Initialize WebDriver for Edge
options = webdriver.EdgeOptions()
options.add_argument('--disable-gpu')
options.add_argument('--window-size=1920,1080')
options.add_argument('--start-maximized')

# Ensure Edge WebDriver is available in PATH
driver = webdriver.Edge(options=options)
wait = WebDriverWait(driver, 60)

# Define the directory for saving downloads
download_dir = r"C:\Users\Pradyumn\Documents\internship"
os.makedirs(download_dir, exist_ok=True)

# Open the Vahan Dashboard URL with retry logic for server errors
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

# Ensure page and dynamic content load completely
time.sleep(5)
driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

# Select Y-Axis Option
y_axis_dropdown = driver.find_element(By.ID, "yaxisVar_label")
driver.execute_script("arguments[0].click();", y_axis_dropdown)
time.sleep(1)
y_axis_items = driver.find_elements(By.XPATH, "//ul[@id='yaxisVar_items']/li")
driver.execute_script("arguments[0].click();", y_axis_items[-2])

# Wait for X-Axis options to load
time.sleep(5)

# Select X-Axis -> 'Vehicle Class'
x_axis_dropdown = driver.find_element(By.ID, "xaxisVar_label")
driver.execute_script("arguments[0].click();", x_axis_dropdown)
time.sleep(1)
x_axis_items = driver.find_elements(By.XPATH, "//ul[@id='xaxisVar_items']/li")
for item in x_axis_items:
    if 'Vehicle Class' in item.text:
        driver.execute_script("arguments[0].click();", item)
        break

# Select 'Calendar Year' and Year '2024'
year_type_dropdown = driver.find_element(By.ID, "selectedYearType_label")
driver.execute_script("arguments[0].click();", year_type_dropdown)
time.sleep(1)
year_type_items = driver.find_elements(By.XPATH, "//ul[@id='selectedYearType_items']/li")
for item in year_type_items:
    if 'Calendar Year' in item.text:
        driver.execute_script("arguments[0].click();", item)
        break

year_dropdown = driver.find_element(By.ID, "selectedYear_label")
driver.execute_script("arguments[0].click();", year_dropdown)
time.sleep(1)
year_items = driver.find_elements(By.XPATH, "//ul[@id='selectedYear_items']/li")
for item in year_items:
    if '2024' in item.text:
        driver.execute_script("arguments[0].click();", item)
        break

# Select each state
state_dropdown = driver.find_element(By.ID, "j_idt35_label")
driver.execute_script("arguments[0].click();", state_dropdown)
time.sleep(1)
state_items = driver.find_elements(By.XPATH, "//ul[@id='j_idt35_items']/li")[1:]

for state_item in state_items:
    driver.execute_script("arguments[0].click();", state_item)
    time.sleep(5)

    # Select RTOs
    rto_dropdown = driver.find_element(By.ID, "selectedRto_label")
    driver.execute_script("arguments[0].click();", rto_dropdown)
    time.sleep(1)
    rto_items = driver.find_elements(By.XPATH, "//ul[@id='selectedRto_items']/li")[1:]

    for rto_item in rto_items:
        driver.execute_script("arguments[0].click();", rto_item)

        refresh_button = driver.find_element(By.ID, "j_idt65")
        driver.execute_script("arguments[0].click();", refresh_button)
        time.sleep(5)

        # Check if "No records found." message exists
        try:
            no_records = driver.find_element(By.XPATH, "//tr[@class='ui-widget-content ui-datatable-empty-message']/td[contains(text(), 'No records found.')]")
            print(f"⚠️ No data available for RTO {rto_item.text}. Skipping to next RTO.")
            continue  # Skip this RTO
        except:
            pass  # Continue if data is available

        # Select Month
        month_dropdown_label = wait.until(EC.element_to_be_clickable((By.ID, "groupingTable:selectMonth_label")))
        driver.execute_script("arguments[0].click();", month_dropdown_label)
        time.sleep(2)

        month_options = wait.until(EC.presence_of_all_elements_located((By.XPATH, "//select[@id='groupingTable:selectMonth_input']/option")))

        for i in range(1, len(month_options)):  # Skip first option (2025)
            month_options = driver.find_elements(By.XPATH, "//select[@id='groupingTable:selectMonth_input']/option")
            month = month_options[i]
            month_value = month.get_attribute("value")

            driver.execute_script(f"document.querySelector('#groupingTable\\\\:selectMonth_input').value = '{month_value}';")
            time.sleep(2)
            driver.execute_script("arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", month)
            print(f"✅ Selected Month: {month.text}")
            time.sleep(3)

            # 🔹 **Download Excel File**
            try:
                download_button = driver.find_element(By.ID, "groupingTable:j_idt79")
                driver.execute_script("arguments[0].click();", download_button)
                time.sleep(3)

                # Move downloaded file to the specific folder
                for file_name in os.listdir(os.getcwd()):
                    if file_name.endswith((".csv", ".xlsx")):
                        src = os.path.join(os.getcwd(), file_name)
                        dst = os.path.join(download_dir, file_name)
                        shutil.move(src, dst)
                        print(f"📂 Saved report for {state_item.text} - {rto_item.text} - {month.text} at {dst}")
            except Exception as e:
                print(f"❌ Download failed for {state_item.text} - {rto_item.text} - {month.text}: {e}")

# Close the browser
driver.quit()
