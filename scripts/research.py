import sys
import json
import time
import os
import google.generativeai as genai

# Dodaj ścieżkę do modułów (root projektu)
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Configuration
CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config.env')
from numizmatyka.scrapers.numista import NumistaScraper
from dotenv import load_dotenv

load_dotenv(CONFIG_FILE)

def load_api_key():
    if not os.path.exists(CONFIG_FILE):
        print(f"DEBUG: Config file not found at {CONFIG_FILE}")
        return None
    with open(CONFIG_FILE, 'r') as f:
        for line in f:
            if line.startswith('GOOGLE_API_KEY='):
                try:
                    key = line.strip().split('=', 1)[1]
                    if key and "TWÓJ_KLUCZ" not in key:
                        return key.strip()
                except IndexError:
                    pass
    return None

# Initial Setup
if len(sys.argv) < 2:
    print("Usage: python research.py <item_id>")
    sys.exit(1)

item_id = sys.argv[1]
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_dir = os.path.join(base_dir, 'data')
items_dir = os.path.join(data_dir, 'items')
uploads_dir = os.path.join(base_dir, 'uploads')
json_file = os.path.join(items_dir, f"{item_id}.json")

if not os.path.exists(json_file):
    print(f"Error: Item {item_id} not found.")
    sys.exit(1)

# Main Logic
def research_coin(item_data, api_key):
    """
    Real AI Research process using Google Gemini.
    """
    print(f"Starting Gemini research for {item_id}...")
    
    if not api_key:
        return {
            "error": "Brak klucza API",
            "notes": "System nie mógł połączyć się z AI. Edytuj plik config.env w folderze numizmatyka i wpisz poprawny klucz Google Gemini API (zaczyna się od AI...)."
        }

    # Configure Gemini
    genai.configure(api_key=api_key)
    
    # Update for Feb 2026: Use Gemini 2.5 Pro for maximum numismatic accuracy
    # as requested (High complexity vision tasks, coin varieties)
    model_name = 'gemini-2.5-pro'
    model = genai.GenerativeModel(model_name)

    # Prepare user prompt
    user_desc = item_data.get('description', '')
    prompt = f"""
    Zidentyfikuj tę monetę/banknot numizmatycznie z najwyższą możliwą precyzją (tryb ekspert).
    Opis użytkownika: "{user_desc}"
    
    Przeprowadź głęboką analizę (Vision) pod kątem: mennicy, odmiany stempla, daty i STANU ZACHOWANIA.
    
    Dostarcz wynik W FORMACIE JSON (wszystkie opisy tekstowe po POLSKU):
    {{
      "identified_as": "Pełna nazwa, Nominał, Rok, Mennica (np. 10 Złotych 1932 London, Głowa Kobiety)",
      "numista_search_query": "Krótka fraza do wyszukiwania w Numista (np. 10 Złotych 1932 Poland)",
      "variety": "Szczegóły odmiany (np. 'bez znaku mennicy', 'wąska data', 'odwrotka') - jeśli dotyczy",
      "composition": "Materiał i próba (np. Srebro .750)",
      "weight_standard": "Waga katalogowa i średnica",
      "grade_estimation": "Szacowany stan (np. Stan III (VF), widoczne przetarcia na awersie)",
      "market_value_range": "Wartość rynkowa w PLN (np. 120 - 150 PLN)",
      "notes": "Ekspercka analiza: rzadkość, potencjalne fałszerstwo, uwagi o patynie/czyszczeniu.",
      "sources": ["Nazwa katalogu 1", "Nazwa katalogu 2"]
    }}

    Jeśli nie masz pewności co do odmiany, wymień możliwe warianty w 'notes'.
    Zwróć TYLKO czysty JSON.
    """

    # Load Image(s)
    images = item_data.get('images', [])
    if not images:
        return {"error": "Brak zdjęć do analizy."}

    # Use the first image for now
    img_path = os.path.join(uploads_dir, images[0])
    
    if not os.path.exists(img_path):
         return {"error": f"Image file not found: {images[0]}"}

    try:
        print(f"Uploading image {img_path} to Gemini...")
        sample_file = genai.upload_file(path=img_path, display_name=f"Coin {item_id}")
        
        print(f"Generating content...")
        response = model.generate_content([prompt, sample_file])
        
        # Parse JSON from response text
        response_text = response.text
        # Clean up code blocks if present
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
             response_text = response_text.split("```")[1].split("```")[0].strip()
             
        ai_data = json.loads(response_text)
        
        # --- NUMISTA INTEGRATION ---
        try:
             search_query = ai_data.get('numista_search_query', '')
             if not search_query:
                 # Fallback if AI didn't provide query
                 import re
                 title = ai_data.get('identified_as', '')
                 # Extract core info like "10 Złotych 1934"
                 clean_title = re.sub(r'[,()\.]', '', title)
                 words = clean_title.split()
                 search_query = " ".join(words[:4]) # First 4 words usually enough

             print(f"Rozpoczynam wyszukiwanie w Numista: '{search_query}'")
             
             # Load credentials
             numista_login = os.getenv('NUMISTA_LOGIN')
             numista_pass = os.getenv('NUMISTA_PASSWORD')
             
             if numista_login and numista_pass:
                 scraper = NumistaScraper(numista_login, numista_pass)
                 scraper.start() # Init driver
                 
                 results = []
                 search_method = "text"
                 
                 # 1. Próba wyszukiwania OBRAZEM (Image Search) - priorytet
                 # Znajdźmy pierwsze zdjęcie do wgrania
                 image_to_upload = None
                 if item_data.get('images'):
                      # Pełna ścieżka do zdjęcia
                      # Skrypt jest w numizmatyka/scripts, uploads w root/numizmatyka/uploads
                      # Ale images w jsonie to tylko nazwa pliku.
                      # Musimy ustalić root. base dir jest w zmiennej base_dir (zdefiniowanej na górze skryptu)
                      # Ups, base_dir jest w if __name__ == main. Ale tutaj jesteśmy w funkcji.
                      # Musimy przekazać ścieżkę albo ją zrekonstruować.
                      
                      # Zmienna globalna uploads_dir jest dostępna, bo skrypt ma strukturę płaską (prawie)
                      # W funkcji research_coin przekazujemy tylko item_data i api_key.
                      # Dodajmy rekonstrukcję sciezki
                      base_dir_local = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                      uploads_dir_local = os.path.join(base_dir_local, 'uploads')
                      
                      img_name = item_data['images'][0]
                      full_img_path = os.path.join(uploads_dir_local, img_name)
                      

                      if os.path.exists(full_img_path):
                          print(f"Próba wyszukiwania obrazem w Numista: {img_name}")
                          # Musimy się zalogować do image search
                          if scraper.login():
                              img_results = scraper.search_by_image(full_img_path)
                              if img_results:
                                  # Filtruj wyniki obrazkowe
                                  # Wymuś sprawdzenie czy słowa kluczowe z zapytania (kraj, rocznik) pasują do wyniku
                                  search_tokens = search_query.lower().split()
                                  filtered_results = []
                                  
                                  # Słownik wykluczeń - jeśli wynik zawiera te słowa, a zapytanie nie, odrzuć
                                  # Np. zapytanie o Kubę, wynik o Boliwii
                                  # Ale tutaj lepiej szukać pozytywów.
                                  
                                  # Pobierz 2 pierwsze tokeny z zapytania (zwykle Kraj + Nominał)
                                  top_tokens = search_tokens[:2]
                                  
                                  for res in img_results:
                                      title = res.get('title', '').lower()
                                      issuer = res.get('issuer', '').lower()
                                      full_text = res.get('full_text', '').lower()
                                      
                                      # Sprawdź czy chociaż jeden z głównych tokenów (Kraj) występuje w wyniku
                                      matches = 0
                                      for token in top_tokens:
                                          if len(token) > 2 and (token in title or token in issuer or token in full_text):
                                              matches += 1
                                      
                                      res['match_score'] = matches
                                      if matches > 0:
                                          filtered_results.append(res)
                                  
                                  # Sortuj po liczbie dopasowań
                                  filtered_results.sort(key=lambda x: x['match_score'], reverse=True)
                                  
                                  if filtered_results:
                                      results = filtered_results
                                      search_method = "image"
                                      print(f"Sukces wyszukiwania obrazem! Znaleziono {len(results)} pasujących kandydatów.")
                                  else:
                                      print("Wyszukiwanie obrazem dało wyniki, ale żaden nie pasował do słów kluczowych (kraj/nominał).")
                                      results = [] # Wymuś fallback na tekst
                      else:
                          print(f"Brak pliku zdjęcia: {full_img_path}")

                 # 2. Jeśli obrazem się nie udało (lub brak wyników), szukaj TEKSTOWO
                 if not results:
                      print(f"Wyszukiwanie tekstowe: '{search_query}'")

                      # Login nie jest wymagany do wyszukiwania tekstowego, ale scraper go obsługuje
                      # Jeśli już próbowaliśmy obrazem to jesteśmy zalogowani.
                      # Jeśli nie, to login() sprawdzi stan.
                      
                      # Ale login jest w if...
                      # Zrobmy fallback text search
                      results = scraper.search_coin(search_query)


                 # Get details of the first result (most likely match)
                 # Szukamy najlepiej pasującego wyniku lub bierzemy pierwszy
                 found_coin = None
                 
                 # Jeśli mamy search_query z Gemini, to pewnie jest dobre
                 if results:
                     # Pobierz szczegóły pierwszego
                     found_coin_url = results[0]['url']
                     print(f"Pobieram szczegóły monety: {results[0]['title']}")
                     details = scraper.get_coin_details(found_coin_url)
                     
                     if details:
                         ai_data['numista_details'] = details
                         ai_data['numista_url'] = found_coin_url
                         
                         # Uzupełnij brakujące dane
                         if not ai_data.get('composition') or ai_data.get('composition') == "Materiał i próba (np. Srebro .750)":
                             ai_data['composition'] = details.get('composition', '')
                             
                         if not ai_data.get('weight_standard') or "Waga katalogowa" in ai_data.get('weight_standard', ''):
                             d_txt = details.get('diameter', '')
                             w_txt = details.get('weight', '')
                             ai_data['weight_standard'] = f"{w_txt}, {d_txt}"
                             
                         # Nakłady
                         if details.get('mintage_data'):
                             ai_data['mintage_table'] = details['mintage_data']
                             
                 else:
                     print("Brak wyników w Numista.")

                 scraper.stop() # Zamknij driver po wszystkim
             else:
                 print("Pominięto Numista: Brak danych logowania w configu.")

        except Exception as e:
            print(f"Błąd integracji z Numista: {e}")
            import traceback
            traceback.print_exc()
        # ---------------------------

        return ai_data

    except Exception as e:
        print(f"Gemini API Error: {e}")
        
        # Debug helper: List available models if we hit a 404 or other error
        try:
            print("--- Debug: Available Models ---")
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    print(f"- {m.name}")
            print("-------------------------------")
        except Exception as list_e:
            print(f"Could not list models: {list_e}")

        return {
            "error": "Błąd połączenia z API.",
            "notes": f"Błąd: {str(e)}. Sprawdź logi (dostępne modele wypisano w konsoli, jeśli klucz jest poprawny)."
        }

# Execute
try:
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    api_key = load_api_key()
    
    # Perform research
    results = research_coin(data, api_key)
    
    # Update Data
    data['research_notes'] = results
    
    # Handle Status
    if "error" in results:
        # Check specifically for missing key error from our function
        if results["error"] == "Brak klucza API":
             data['status'] = 'error_no_key' 
        else:
             data['status'] = 'completed' # Completed but with error notes shown
    else:
        data['status'] = 'completed'
        if 'identified_as' in results:
            data['title'] = results['identified_as']

    # Write back
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print(f"Research completed for {item_id}")

except Exception as e:
    print(f"CRITICAL SCRIPT ERROR: {e}")
    # Log error state to file?
    with open(json_file, 'r+', encoding='utf-8') as f:
        d = json.load(f)
        d['status'] = 'error_script'
        f.seek(0)
        json.dump(d, f)
