import time
import os
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from .driver_factory import get_headless_driver

class NumistaScraper:
    BASE_URL = "https://en.numista.com"
    LOGIN_URL = "https://en.numista.com/connexion/connecter.php"

    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.driver = None

    def start(self):
        """Inicjalizuje driver"""
        print("Inicjalizacja przeglądarki...")
        self.driver = get_headless_driver()

    def stop(self):
        """Zamyka driver"""
        if self.driver:
            self.driver.quit()

    def login(self):
        """
        Loguje się do serwisu Numista.
        Zwraca True jeśli logowanie się powiodło.
        """
        if not self.driver:
            self.start()

        print(f"Wchodzę na stronę logowania: {self.LOGIN_URL}")
        self.driver.get(self.LOGIN_URL)

        try:
            # Czekaj na załadowanie body
            print("Czekam na stronę...")
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            
            # Znajdź poprawne pola (zanalizowane via debug)
            print("Szukam pól logowania...")
            email_input = self.driver.find_element(By.NAME, "connexion_pseudo")
            password_input = self.driver.find_element(By.NAME, "connexion_mdp")
            
            print("Wypełniam dane...")
            email_input.send_keys(self.username)
            password_input.send_keys(self.password)

            # Kliknij przycisk logowania
            submit_btn = self.driver.find_element(By.NAME, "bouton")
            submit_btn.click()

            
            # Kliknij przycisk logowania
            # submit_btn = self.driver.find_element(By.XPATH, "//button[@type='submit'] | //input[@type='submit']")
            # submit_btn.click()

            print("Wysłano formularz. Czekam na przeładowanie...")
            # Use explicit wait instead of sleep
            WebDriverWait(self.driver, 20).until(
                lambda d: any(x in d.page_source for x in ["signout.php", "My coins", "My dashboard", "Log out", "Incorrect login"])
            )

            # Sprawdź czy jesteśmy zalogowani
            # Szukamy elementu, który widzi tylko zalogowany user, np. "My account" lub link do wylogowania
            src = self.driver.page_source
            if "signout.php" in src or "My coins" in src or "My dashboard" in src or "Log out" in src or "My collection" in self.driver.title:
                print("Logowanie udane!")
                return True
            else:
                print("Nie udało się zalogować.")
                if "Incorrect login" in src or "Invalid password" in src:
                    print("Przyczyna: Nieprawidłowy login lub hasło.")
                if "cf-turnstile" in src and "challenge" in src:
                    print("Przyczyna: CAPTCHA / Cloudflare Turnstile zablokowało request.")
                
                print("--- Fragment zrodla po probie logowania ---")
                # Szukamy nagłówków lub errorów
                try:
                    print(self.driver.find_element(By.TAG_NAME, "h1").text)
                except:
                    pass
                print(src[:2000]) # Dump startu strony
                return False

        except Exception as e:
            print(f"Błąd podczas logowania: {e}")
            if self.driver:
                 print(f"Tytuł strony: {self.driver.title}")
                 print(f"URL: {self.driver.current_url}")
                 # Debug source for form fields
                 src = self.driver.page_source
                 if "name=\"email\"" in src:
                     print("Znaleziono name='email' w źródle.")
                 elif "name=\"login\"" in src:
                     print("Znaleziono name='login' w źródle.")
                 else:
                     print("Nie znaleziono standardowych pól logowania w źródle.")
                     print("--- Zrodlo strony (poczatek) ---")
                     print(src[:2000]) 
                     print("--------------------------------") 
            self.driver.save_screenshot("debug_error.png")
            return False

    def accept_cookies(self):
        try:
            # Szukamy przycisku do akceptacji cookies (zwykle "Agree", "I accept")
            # Numista używa CMP (np. Quantcast)
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            for btn in buttons:
                txt = btn.text.lower()
                if "agree" in txt or "accept" in txt or "consent" in txt:
                    if btn.is_displayed():
                        print(f"Klikam przycisk cookies: {btn.text}")
                        btn.click()
                        time.sleep(2)
                        return
        except:
            pass

    def search_coin(self, query):
        """
        Wyszukuje monetę i zwraca listę wyników (tytuł, link).
        """
        import urllib.parse
        import re
        if not self.driver:
            self.start()
        
        encoded_query = urllib.parse.quote(query)
        search_url = f"{self.BASE_URL}/catalogue/index.php?r={encoded_query}&ct=coin"
        print(f"Szukam: {query} -> {search_url}")
        
        self.driver.get(search_url)
        time.sleep(3) # Czekaj na wyniki
        
        self.accept_cookies() # Akceptacja cookies
        
        # Sprawdź czy nie zostaliśmy przekierowani bezpośrednio do monety
        if "/catalogue/pieces" in self.driver.current_url:
            print("Przekierowano bezpośrednio do strony monety.")
            return [{"title": self.driver.title, "url": self.driver.current_url}]
        
        results = []
        try:
            # Selektor dla wyników wyszukiwania
            # Analiza pokazała, że linki mogą mieć postać "/12345" lub "/catalogue/pieces12345.html"
            all_links = self.driver.find_elements(By.TAG_NAME, "a")
            print(f"DEBUG: Ilość wszystkich linków: {len(all_links)}") 
            
            seen_urls = set()
            for link in all_links:
                try:
                    href = link.get_attribute('href')
                    if not href: continue
                    
                    is_coin_link = False
                    
                    # Sprawdzanie czy link wyglada na monetę
                    if "catalogue/pieces" in href:
                        is_coin_link = True
                    elif re.search(r'numista\.com/\d+$', href): # Linki typu numista.com/12345
                        is_coin_link = True
                        
                    if is_coin_link and href not in seen_urls:
                        title = link.text.strip()
                        
                        if not title:
                            img = link.find_elements(By.TAG_NAME, "img")
                            if img:
                                title = img[0].get_attribute("alt") or img[0].get_attribute("title")
                        
                        if title:
                            # Filtrujemy śmieciowe tytuły
                            if title.lower() in ['available for swap', 'poland']: # Wykluczenia ikon
                                continue
                                
                            print(f"Znaleziono: {title} -> {href}") # DEBUG
                            results.append({"title": title, "url": href})
                            seen_urls.add(href)
                except Exception as e:
                    continue 

            if not results:
                 print("--- DEBUG: Brak wyników. Zapisuję debug_results.html ---")
                 with open("debug_results.html", "w", encoding="utf-8") as f:
                     f.write(self.driver.page_source)
                 
                 print("--- Zrzut tekstu strony: ---")
                 print(self.driver.find_element(By.TAG_NAME, "body").text[:500])
                 print("-------------------------------------------------")
                   
            print(f"Znaleziono {len(results)} unikalnych wyników.")
            return results
                   
        except Exception as e:
            print(f"Błąd podczas wyszukiwania: {e}")
            return []

    def search_by_image(self, image_path):
        """
        Wyszukuje monetę, wgrywając jej zdjęcie do wyszukiwarki Numista.
        """
        import os
        import requests
        import re
        
        if not self.driver:
            self.start()

        if not os.path.exists(image_path):
            print(f"Błąd: Plik obrazu nie istnieje: {image_path}")
            return []

        search_url = f"{self.BASE_URL}/catalogue/index.php"
        # URL uploadu wziety ze skryptu JS: 'upload_search_image.php' (relatywny do catalogue/)
        upload_url = f"{self.BASE_URL}/catalogue/upload_search_image.php"

        print(f"Wchodzę na stronę wyszukiwania: {search_url}")
        self.driver.get(search_url)
        time.sleep(2)
        
        self.accept_cookies()

        try:
            print(f"Wgrywam zdjęcie (metoda HTTP): {image_path}")
            
            # 1. Pobierz CSRF Token ze źródła strony
            src = self.driver.page_source
            csrf_match = re.search(r"form\.append\('csrf_token', '([a-f0-9]+)'\)", src)
            
            if not csrf_match:
                 # Sprobujmy alternatywnego regexa, moze byc w cudzysłowach "
                 csrf_match = re.search(r"form\.append\('csrf_token',\s*'([a-f0-9]+)'\)", src)
                 
            if not csrf_match:
                print("Błąd: Nie znaleziono CSRF tokenu dla uploadu zdjęcia.")
                return []
            
            csrf_token = csrf_match.group(1)
            print(f"Pobrano CSRF Token: {csrf_token}")
            
            # 2. Wykonaj request uploadu poza Selenium (używając cookies z sesji)
            cookies = {c['name']: c['value'] for c in self.driver.get_cookies()}
            headers = {
                'User-Agent': self.driver.execute_script("return navigator.userAgent;"),
                'Referer': search_url,
                'X-Requested-With': 'XMLHttpRequest' # Ważne dla AJAX
            }
            
            files = {'upload': (os.path.basename(image_path), open(image_path, 'rb'), 'image/jpeg')}
            data = {'csrf_token': csrf_token}
            
            print(f"Wysłanie POST do {upload_url}...")
            response = requests.post(upload_url, files=files, data=data, cookies=cookies, headers=headers)
            
            if response.status_code != 200:
                print(f"Błąd uploadu: {response.status_code} - {response.text[:100]}")
                return []
            
            uploaded_filename = response.text.strip()
            print(f"Otrzymano nazwę pliku z serwera: {uploaded_filename}")
            
            if not uploaded_filename or "error" in uploaded_filename.lower() or "<" in uploaded_filename:
                 print(f"Nieprawidłowa odpowiedź serwera: {uploaded_filename}")
                 return []
            
            # 3. Wstrzyknij wartość do hidden inputa image1_input i dodaj wizualizację (opcjonalne ale dobre dla debugu)
            # Skrypt Numisty robi: $(`#image${index}_input`).val(response.trim());
            # Zakładamy index=1
            js_injection = f"""
            document.getElementById('image1_input').value = '{uploaded_filename}';
            """
            self.driver.execute_script(js_injection)
            print("Wstrzyknięto ID zdjęcia do formularza.")
            
            # 4. Kliknij Search
            search_btn = self.driver.find_element(By.XPATH, "//input[@value='Search']")
            search_btn.click()
            
            print("Wysłano formularz ze zdjęciem. Czekam na wyniki...")
            time.sleep(5)
            
            # Teraz parsujemy wyniki - ta sama logika co w search_coin
            return self._parse_search_results()
            
        except Exception as e:
            print(f"Błąd podczas wyszukiwania obrazem: {e}")
            # Debug source if fail
            # print(self.driver.page_source[:1000])
            return []

    def _parse_search_results(self):
        """Pomocnicza funkcja parsująca wyniki z obecnej strony"""
        import re
        from bs4 import BeautifulSoup
        results = []
        
        try:
            # Używamy BeautifulSoup bo jest szybsze i dokładniejsze niż iteracja przez Selenium
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Szukamy tabeli wyników
            # Zwykle jest to tabela z klasą 'resultats' lub po prostu lista linków
            # Sprawdźmy wszystkie linki wewnątrz kontenera wyników
            
            # Strategia 1: Tabela wyników (standardowy widok)
            rows = soup.find_all('tr')
            for row in rows:
                try:
                    # Szukamy linku do monety w wierszu
                    link = row.find('a', href=re.compile(r'/catalogue/pieces\d+\.html|/catalogue/pieces\.php\?id=\d+'))
                    if not link:
                         # Moze link jest bezposredni np /9191
                         link = row.find('a', href=re.compile(r'^\/\d+$'))
                    
                    if link:
                        href = link['href']
                        if not href.startswith('http'):
                            href = self.BASE_URL + href if href.startswith('/') else self.BASE_URL + '/' + href
                            
                        title = link.get_text(strip=True)
                        if not title:
                            img = link.find('img')
                            if img:
                                title = img.get('alt') or img.get('title')
                        
                        # Próba wyciagnięcia emitenta (Issuer) z innych komórek wiersza
                        # Zwykle pierwsza kolumna to Issuer
                        cols = row.find_all('td')
                        issuer = ""
                        if cols and len(cols) > 1:
                            issuer = cols[0].get_text(strip=True)
                        
                        # Dodatkowe info z tytułu linku (np. '10 Centavos (Copper-nickel)')
                        full_text = row.get_text(" ", strip=True)

                        if title and "swap" not in title.lower():
                            results.append({
                                "title": title, 
                                "url": href,
                                "issuer": issuer,
                                "full_text": full_text
                            })
                except Exception as e:
                    continue

            # Strategia 2: Grid widok (jeśli tabela zawiedzie lub jest pusty wynik)
            if not results:
                links = soup.find_all('a', href=re.compile(r'/catalogue/pieces\d+\.html|^\/\d+$'))
                seen_urls = set()
                for link in links:
                    href = link['href']
                    if href in seen_urls: continue
                    
                    if not href.startswith('http'):
                        href = self.BASE_URL + href if href.startswith('/') else self.BASE_URL + '/' + href
                    
                    title = link.get_text(strip=True)
                    if not title:
                        img = link.find('img')
                        title = img.get('alt') if img else "Unknown Coin"
                        
                    results.append({
                        "title": title,
                        "url": href,
                        "issuer": "", # W gridzie ciężko o emitenta bezpośrednio
                        "full_text": title
                    })
                    seen_urls.add(href)
            
            print(f"Znaleziono {len(results)} wyników.")
            return results
        except Exception as e:
            print(f"Błąd parsowania wyników (BS4): {e}")
            return []


    def get_coin_details(self, coin_url):
        """
        Pobiera szczegóły monety z podanego URL.
        """
        import re
        if not self.driver:
            self.start()
            
        print(f"Pobieram szczegóły: {coin_url}")
        self.driver.get(coin_url)
        time.sleep(2)
        
        self.accept_cookies() # Upewnij się że cookies zaakceptowane
        
        details = {'url': coin_url}
        try:
             details['title'] = self.driver.title
             
             # Pobranie całego tekstu strony do parsowania regexami
             body_text = self.driver.find_element(By.TAG_NAME, "body").text
             
             # Helper do regexów
             def extract(pattern, text):
                 m = re.search(pattern, text, re.IGNORECASE)
                 return m.group(1).strip() if m else None

             details['issuer'] = extract(r"Issuer\s+(.*?)\n", body_text)
             details['period'] = extract(r"Period\s+(.*?)\n", body_text)
             details['type'] = extract(r"Type\s+(.*?)\n", body_text)
             details['years'] = extract(r"Years\s+(.*?)\n", body_text)
             details['value'] = extract(r"Value\s+(.*?)\n", body_text)
             details['currency'] = extract(r"Currency\s+(.*?)\n", body_text)
             details['composition'] = extract(r"Composition\s+(.*?)\n", body_text)
             details['weight'] = extract(r"Weight\s+(.*?)\n", body_text)
             details['diameter'] = extract(r"Diameter\s+(.*?)\n", body_text)
             details['shape'] = extract(r"Shape\s+(.*?)\n", body_text)
             
             # Pobranie obrazka (awers/rewers)
             try:
                 # Standardowy selektor obrazka monety
                 # Szukamy obrazków w sekcji skojarzonej z 'obverse' lub po prostu największy obrazek monety
                 # Często jest to id="obverse" lub klasa "coin_image"
                 # Struktura Numista: <div class="main_image"> ... <img ... >
                 images = self.driver.find_elements(By.CSS_SELECTOR, "#couverture_fiche img")
                 if not images:
                      images = self.driver.find_elements(By.CSS_SELECTOR, ".main_image img")

                 if images:
                     details['image_url'] = images[0].get_attribute("src")
             except: pass

             # Próba pobrania tabeli roczników (Mintage)
             try:
                 year_rows = []
                 mintage_idx = -1 # Nieznana kolumna
                 
                 # Szukamy tabeli
                 tables = self.driver.find_elements(By.TAG_NAME, "table")
                 for tbl in tables:
                     txt = tbl.text
                     if "Mintage" in txt or "Date" in txt:
                         # Sprawdź nagłówki
                         headers = tbl.find_elements(By.TAG_NAME, "th")
                         if not headers: # Może pierwsze tr to nagłówki
                             rows = tbl.find_elements(By.TAG_NAME, "tr")
                             if rows:
                                 headers = rows[0].find_elements(By.TAG_NAME, "td")
                         
                         # Znajdź indeks kolumny Mintage
                         for i, h in enumerate(headers):
                             h_txt = h.text.strip().lower()
                             if "mintage" in h_txt:
                                 mintage_idx = i
                                 break
                         
                         year_rows = tbl.find_elements(By.TAG_NAME, "tr")[1:] # Pomiń nagłówek
                         break
                 
                 mintages = []
                 if year_rows and mintage_idx >= 0:
                     for row in year_rows:
                         cols = row.find_elements(By.TAG_NAME, "td")
                         if len(cols) > mintage_idx:
                             try:
                                 y = cols[0].text.strip()
                                 m = cols[mintage_idx].text.strip()
                                 # Czy rok wygląda na rok?
                                 if re.match(r'\d{4}', y):
                                     mintages.append({'year': y, 'mintage': m})
                             except: pass
                 else:
                     # Fallback - jeśli nie znaleźliśmy nagłówka, bierzemy 2 kolumnę jako mintage
                     if year_rows:
                          for row in year_rows:
                             cols = row.find_elements(By.TAG_NAME, "td")
                             if len(cols) >= 2:
                                 y = cols[0].text.strip()
                                 m = cols[1].text.strip() # Zakładamy że 2 kolumna to mintage
                                 if re.match(r'\d{4}', y):
                                     mintages.append({'year': y, 'mintage': m})

                 details['mintage_data'] = mintages[:20] 
             except Exception as e:
                 print(f"Błąd parsowania roczników: {e}")

             return details
        except Exception as e:
            print(f"Błąd pobierania szczegółów: {e}")
            return None
