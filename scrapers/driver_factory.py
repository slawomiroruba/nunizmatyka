import undetected_chromedriver as uc
from selenium.webdriver.chrome.options import Options

def get_headless_driver():
    """
    Konfiguruje i zwraca instancję przeglądarki undetected-chromedriver.
    """
    options = uc.ChromeOptions()
    # options.add_argument("--headless=new") # UC headless mode
    # options.add_argument("--window-size=1920,1080")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    # Mask user agent further just in case
    # options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")

    # Używamy trybu headless wbudowanego w UC, ale często lepiej działają argumenty
    # W środowisku serwerowym (bez GUI) headless=True jest konieczne.
    # Wymuszamy wersję 144, bo system ma 144, a driver ściąga się za nowy (145)
    # Zmiana: headless=False, będziemy używać Xvfb (wirtualny ekran)
    
    driver = uc.Chrome(options=options, headless=False, use_subprocess=True, version_main=144)
    
    return driver
