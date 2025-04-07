import os
import time
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from pyvirtualdisplay import Display
from tqdm import tqdm
import pandas as pd
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('vahan_scraper.log'),
        logging.StreamHandler()
    ]
)

# Load environment variables
load_dotenv()

class VahanScraper:
    def __init__(self):
        self.driver = None
        self.display = None
        self.download_dir = os.path.join(os.getcwd(), "Data")
        os.makedirs(self.download_dir, exist_ok=True)
        self.setup_driver()

    def setup_driver(self):
        """Initialize Chrome WebDriver with proper configuration"""
        try:
            # Start virtual display for headless mode
            self.display = Display(visible=0, size=(1920, 1080))
            self.display.start()

            # Chrome options
            options = webdriver.ChromeOptions()
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--window-size=1920,1080')
            
            # Download preferences
            prefs = {
                "download.default_directory": self.download_dir,
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "safebrowsing.enabled": False
            }
            options.add_experimental_option("prefs", prefs)

            # Initialize WebDriver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            self.driver.implicitly_wait(10)
            logging.info("WebDriver initialized successfully")

        except Exception as e:
            logging.error(f"Failed to initialize WebDriver: {str(e)}")
            self.cleanup()
            raise

    def safe_click(self, element):
        """Click element using JavaScript to avoid interception issues"""
        self.driver.execute_script("arguments[0].click();", element)

    def load_page(self, url, max_retries=3):
        """Load page with retry mechanism"""
        for attempt in range(max_retries):
            try:
                self.driver.get(url)
                WebDriverWait(self.driver, 30).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body")))
                return True
            except Exception as e:
                logging.warning(f"Attempt {attempt + 1}: Failed to load page - {str(e)}")
                time.sleep(10)
        return False

    def select_dropdown_option(self, dropdown_id, option_text):
        """Select an option from dropdown by visible text"""
        try:
            dropdown = WebDriverWait(self.driver, 20).until(
                EC.element_to_be_clickable((By.ID, f"{dropdown_id}_label")))
            self.safe_click(dropdown)
            
            items = WebDriverWait(self.driver, 20).until(
                EC.presence_of_all_elements_located(
                    (By.XPATH, f"//ul[@id='{dropdown_id}_items']/li")))
            
            for item in items:
                if option_text in item.text:
                    self.safe_click(item)
                    time.sleep(2)
                    return True
            return False
        except Exception as e:
            logging.error(f"Error selecting {option_text} from {dropdown_id}: {str(e)}")
            return False

    def process_state_rto_data(self):
        """Main scraping logic for states and RTOs"""
        try:
            # Select Y-Axis
            if not self.select_dropdown_option("yaxisVar", "Vehicle Category"):
                raise Exception("Failed to select Y-Axis")

            # Select X-Axis
            if not self.select_dropdown_option("xaxisVar", "Vehicle Class"):
                raise Exception("Failed to select X-Axis")

            # Select Year Type and Year
            if not self.select_dropdown_option("selectedYearType", "Calendar Year"):
                raise Exception("Failed to select Year Type")
            if not self.select_dropdown_option("selectedYear", "2024"):
                raise Exception("Failed to select Year")

            # Process States
            states = WebDriverWait(self.driver, 20).until(
                EC.presence_of_all_elements_located(
                    (By.XPATH, "//ul[@id='j_idt35_items']/li")))[1:]  # Skip first empty item

            for state in tqdm(states, desc="Processing States"):
                state_name = state.text.strip()
                if not state_name:
                    continue

                self.safe_click(state)
                time.sleep(3)

                # Process RTOs
                try:
                    rto_dropdown = WebDriverWait(self.driver, 20).until(
                        EC.element_to_be_clickable((By.ID, "selectedRto_label")))
                    self.safe_click(rto_dropdown)
                    
                    rto_items = WebDriverWait(self.driver, 20).until(
                        EC.presence_of_all_elements_located(
                            (By.XPATH, "//ul[@id='selectedRto_items']/li")))[1:]

                    for rto in tqdm(rto_items, desc=f"RTOs in {state_name}", leave=False):
                        rto_name = rto.text.strip()
                        self.safe_click(rto)
                        time.sleep(2)

                        # Refresh data
                        refresh_btn = WebDriverWait(self.driver, 20).until(
                            EC.element_to_be_clickable((By.ID, "j_idt65")))
                        self.safe_click(refresh_btn)
                        time.sleep(3)

                        # Skip if no data
                        try:
                            self.driver.find_element(By.XPATH, 
                                "//tr[contains(@class,'ui-datatable-empty-message')]")
                            continue
                        except:
                            pass

                        # Process months
                        self.process_monthly_data(state_name, rto_name)

                except Exception as e:
                    logging.error(f"Error processing RTOs for {state_name}: {str(e)}")
                    continue

        except Exception as e:
            logging.error(f"Error in main scraping process: {str(e)}")
            raise

    def process_monthly_data(self, state_name, rto_name):
        """Handle monthly data download for a specific RTO"""
        try:
            month_dropdown = WebDriverWait(self.driver, 20).until(
                EC.element_to_be_clickable((By.ID, "groupingTable:selectMonth_label")))
            self.safe_click(month_dropdown)
            
            month_options = WebDriverWait(self.driver, 20).until(
                EC.presence_of_all_elements_located(
                    (By.XPATH, "//select[@id='groupingTable:selectMonth_input']/option")))

            for month in month_options[1:]:  # Skip first empty option
                month_name = month.text.strip()
                month_value = month.get_attribute("value")
                
                self.driver.execute_script(
                    f"document.querySelector('#groupingTable\\:selectMonth_input').value = '{month_value}';")
                self.driver.execute_script(
                    "document.querySelector('#groupingTable\\:selectMonth_input').dispatchEvent(new Event('change'))")
                time.sleep(2)

                # Download report
                try:
                    download_btn = WebDriverWait(self.driver, 20).until(
                        EC.element_to_be_clickable((By.ID, "groupingTable:j_idt79")))
                    self.safe_click(download_btn)
                    time.sleep(5)  # Allow time for download
                    
                    # Rename downloaded file
                    self.rename_latest_file(state_name, rto_name, month_name)
                    
                except Exception as e:
                    logging.error(f"Download failed for {state_name}/{rto_name}/{month_name}: {str(e)}")

        except Exception as e:
            logging.error(f"Error processing months for {state_name}/{rto_name}: {str(e)}")

    def rename_latest_file(self, state, rto, month):
        """Rename the most recently downloaded file"""
        try:
            files = sorted(
                [f for f in os.listdir(self.download_dir) if f.endswith(('.csv', '.xlsx'))],
                key=lambda x: os.path.getmtime(os.path.join(self.download_dir, x)),
                reverse=True
            )
            
            if files:
                original = os.path.join(self.download_dir, files[0])
                new_name = f"{state}_{rto}_{month}{os.path.splitext(files[0])[1]}"
                new_path = os.path.join(self.download_dir, new_name)
                os.rename(original, new_path)
                logging.info(f"Saved: {new_name}")
                
        except Exception as e:
            logging.error(f"Error renaming file: {str(e)}")

    def cleanup(self):
        """Clean up resources"""
        try:
            if self.driver:
                self.driver.quit()
        except:
            pass
        
        try:
            if self.display:
                self.display.stop()
        except:
            pass

    def run(self):
        """Main execution method"""
        try:
            if not self.load_page("https://vahan.parivahan.gov.in/vahan4dashboard/vahan/view/reportview.xhtml"):
                raise Exception("Failed to load Vahan dashboard after multiple attempts")

            self.process_state_rto_data()
            logging.info("Scraping completed successfully")

        except Exception as e:
            logging.error(f"Scraping failed: {str(e)}")
            raise
        finally:
            self.cleanup()

if __name__ == "__main__":
    scraper = VahanScraper()
    scraper.run()
