# System Numizmatyka

A Python-based numismatic research tool that integrates with:
- **Google Gemini 2.5 Pro** for AI-based coin identification and grading.
- **Numista.com** for scraping catalog data (text and image search).

## Setup
1. Clone the repository.
2. Copy `config.example.env` to `config.env`:
   ```bash
   cp config.example.env config.env
   ```
3. Fill in your `GOOGLE_API_KEY` and Numista credentials in `config.env`.

## Usage
Run the research script for a specific coin ID:
```bash
python3 scripts/research.py <coin_id>
```
Example:
```bash
python3 scripts/research.py coin_69939e6402b4e
```

## Structure
- `scripts/`: Main execution scripts (research, scraper).
- `scrapers/`: Selenium/BeautifulSoup scrapers for Numista.
- `data/items/`: JSON storage for coin data.
- `uploads/`: Images storage.

## Requirements
- Python 3.10+
- Selenium
- BeautifulSoup4
- google-generativeai
- undetected-chromedriver
