import requests
import time
import random
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Create session with retry strategy
session = requests.Session()

# Configure retry strategy
retry_strategy = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
)
adapter = HTTPAdapter(max_retries=retry_strategy)
session.mount("http://", adapter)
session.mount("https://", adapter)

# Simplified headers - remove suspicious ones
headers = {
    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'accept-language': 'en-US,en;q=0.9',
    'accept-encoding': 'gzip, deflate, br',
    'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'referer': 'https://www.businesswire.com/',
    'sec-fetch-dest': 'document',
    'sec-fetch-mode': 'navigate',
    'sec-fetch-site': 'same-origin',
    'upgrade-insecure-requests': '1',
}

# Test initial request
response = session.get('https://www.businesswire.com/newsroom', headers=headers)
print(f"Initial test: {response.status_code}")
if response.status_code != 200:
    print("Still blocked, trying with different approach...")
    # Try without some headers
    minimal_headers = {
        'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    }
    response = session.get('https://www.businesswire.com/newsroom', headers=minimal_headers)
    print(f"Minimal headers: {response.status_code}")


from google import genai
from google.genai import types
import os
from bs4 import BeautifulSoup
import random

from dotenv import load_dotenv
import os

# Playwright imports for fallback
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("Playwright not available. Install with: pip install playwright && playwright install")

load_dotenv()
gemini_api_key = os.getenv("GEMINI_API_KEY")



substrings = ["NYSE", "Nasdaq"]

for page_num in range(1, 2):
    print('page', page_num)
    params = {'page': str(page_num)}

    response = requests.get(
    "https://proxy.webshare.io/api/v2/proxy/list/?mode=direct&page=1&page_size=25",
    headers={"Authorization": "Token rxzwwneuivplz158xnxlmwl4t2hangr0anucxqr3"}
    )

    def format_proxies(response_json):
      # Parse the JSON and extract the proxy information
      proxies = response_json.get('results', [])

      # Format each proxy into the desired format
      formatted_proxies = [
          f"http://{proxy['username']}:{proxy['password']}@{proxy['proxy_address']}:{proxy['port']}"
          for proxy in proxies if all(k in proxy for k in ['username', 'password', 'proxy_address', 'port'])
      ]
      return formatted_proxies
    proxy_list = format_proxies(response.json())
    random_proxy = random.choice(proxy_list)
    proxies = {
          'http': random_proxy,
          'https': random_proxy
      }
    print (proxies)
    # Add random delay to avoid rate limiting
    time.sleep(random.uniform(2, 5))
    
    response = session.get('https://www.businesswire.com/newsroom', params=params, headers=headers, proxies=proxies)
    print(f"Page {page_num} status: {response.status_code}")
    
    if response.status_code == 403:
        print("Blocked by antibot, trying with different proxy...")
        # Try with a different proxy
        random_proxy = random.choice(proxy_list)
        proxies = {
            'http': random_proxy,
            'https': random_proxy
        }
        print(f"New proxy: {proxies}")
        time.sleep(random.uniform(5, 10))  # Longer wait
        response = session.get('https://www.businesswire.com/newsroom', params=params, headers=headers, proxies=proxies)
        print(f"Retry status: {response.status_code}")
    
    if response.status_code != 200:
        print(f"Failed to access page {page_num} with requests, trying Playwright...")
        if PLAYWRIGHT_AVAILABLE:
            try:
                with sync_playwright() as p:
                    # Try with different browser options
                    browser = p.chromium.launch(
                        headless=True,
                        args=[
                            '--no-sandbox',
                            '--disable-blink-features=AutomationControlled',
                            '--disable-dev-shm-usage',
                            '--disable-web-security',
                            '--disable-features=VizDisplayCompositor'
                        ]
                    )
                    context = browser.new_context(
                        user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                        viewport={'width': 1920, 'height': 1080},
                        extra_http_headers={
                            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                            'Accept-Language': 'en-US,en;q=0.9',
                            'Accept-Encoding': 'gzip, deflate, br',
                        }
                    )
                    playwright_page = context.new_page()
                    
                    # Add stealth script
                    playwright_page.add_init_script("""
                        Object.defineProperty(navigator, 'webdriver', {
                            get: () => undefined,
                        });
                    """)
                    
                    playwright_page.goto(f'https://www.businesswire.com/newsroom?page={page_num}', wait_until='networkidle')
                    time.sleep(5)  # Wait longer for page to load
                    content = playwright_page.content()
                    browser.close()
                    
                    print(f"Playwright success! Content length: {len(content)}")
                    soup = BeautifulSoup(content, 'html.parser')
            except Exception as e:
                print(f"Playwright also failed: {e}")
                continue
        else:
            print("Playwright not available, skipping page...")
            continue
    else:
        print(f"Success! Content length: {len(response.text)}")
        soup = BeautifulSoup(response.text, 'html.parser')
    divs = soup.find_all('div', {'class': 'w-full overflow-hidden'})

    for div in divs:
        print ('b')
        a_tag = div.find('a')
        if a_tag is None:
            continue

        raw_text = div.text
        for sub in substrings:
            time.sleep(5)
            if sub in raw_text:
                href = a_tag.get('href')
                print(href)
                print(raw_text)

                after_sub = raw_text.split(sub, 1)[1]
                possible_symbol = after_sub.split(')', 1)[0].strip()
                print(possible_symbol)

                article_url = 'https://www.businesswire.com' + href
                response_1 = session.get(article_url, headers=headers)
                
                if response_1.status_code != 200 and PLAYWRIGHT_AVAILABLE:
                    print(f"Article request failed, trying Playwright for: {article_url}")
                    try:
                        with sync_playwright() as p:
                            browser = p.chromium.launch(
                                headless=True,
                                args=[
                                    '--no-sandbox',
                                    '--disable-blink-features=AutomationControlled',
                                    '--disable-dev-shm-usage',
                                    '--disable-web-security',
                                ]
                            )
                            context = browser.new_context(
                                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                                viewport={'width': 1920, 'height': 1080}
                            )
                            page = context.new_page()
                            page.add_init_script("""
                                Object.defineProperty(navigator, 'webdriver', {
                                    get: () => undefined,
                                });
                            """)
                            page.goto(article_url, wait_until='networkidle')
                            time.sleep(3)
                            content = page.content()
                            browser.close()
                            soup_1 = BeautifulSoup(content, 'html.parser')
                    except Exception as e:
                        print(f"Playwright failed for article: {e}")
                        continue
                else:
                    soup_1 = BeautifulSoup(response_1.text, 'html.parser')
                paragraphs = soup_1.find_all('p')

                paragraph_texts = [p.text.strip() for p in paragraphs if p.text.strip()]
                clean_text = ' '.join(paragraph_texts)

                api_key = gemini_api_key
                client = genai.Client(api_key=api_key)
                prompt = (
                    "Based on the provided text, answer only 'Yes' or 'No' followed by a short explanation (maximum one sentence): "
                    "Is the text about quarterly results?"
                )

                response = client.models.generate_content(
                    model="gemma-3-27b-it",
                    contents=[
                        types.Part.from_bytes(
                            data=clean_text.encode('utf-8'),
                            # mime_type='text/plain',
                              config={
                            "response_mime_type": "application/json",
                            # "response_schema": list[Recipe],
                        },
                        ),
                        prompt
                    ]
                )
                print(response.text)
                print('YYYYYYYYYYYYYYYYYYYYYYY')
                break