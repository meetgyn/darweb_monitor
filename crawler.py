import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse
import time

class DarkWebCrawler:
    def __init__(self, tor_manager, database):
        self.tor_manager = tor_manager
        self.db = database
        self.session = self._create_tor_session()
        self.visited_urls = set()
        self.max_depth = 2

    def _create_tor_session(self):
        session = requests.Session()
        session.proxies = {
            'http': f'socks5://127.0.0.1:9050',
            'https': f'socks5://127.0.0.1:9050'
        }
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; rv:91.0) Gecko/20100101 Firefox/91.0'
        })
        return session

    def crawl_url(self, url, keywords, depth=0):
        if depth > self.max_depth or url in self.visited_urls:
            return []
        
        self.visited_urls.add(url)
        results = []
        
        try:
            print(f"Crawling: {url}")
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 200:
                # Verifica se é uma página de busca
                if self._is_search_engine(url):
                    search_results = self._process_search_engine(url, response.text, keywords)
                    for search_url in search_results:
                        results.extend(self.crawl_url(search_url, keywords, depth + 1))
                else:
                    # Processa a página normal
                    page_results = self._process_page(url, response.text, keywords)
                    results.extend(page_results)
                    
                    # Encontra e segue links
                    if depth < self.max_depth:
                        links = self._extract_links(url, response.text)
                        for link in links:
                            results.extend(self.crawl_url(link, keywords, depth + 1))
            
            # Renova a conexão Tor periodicamente
            if len(self.visited_urls) % 5 == 0:
                self.tor_manager.renew_connection()
                self.session = self._create_tor_session()
                
        except Exception as e:
            print(f"Erro ao acessar {url}: {e}")
        
        return results

    def _is_search_engine(self, url):
        search_indicators = ['search', 'query', 'q=', 'engine', 'finder']
        parsed_url = urlparse(url)
        netloc = parsed_url.netloc.lower()
        query = parsed_url.query.lower()
        
        return any(indicator in netloc or indicator in query for indicator in search_indicators)

    def _process_search_engine(self, url, html, keywords):
        soup = BeautifulSoup(html, 'html.parser')
        results = []
        
        # Tenta encontrar links de resultados (adaptar conforme necessário)
        for link in soup.find_all('a', href=True):
            href = link['href']
            absolute_url = urljoin(url, href)
            
            # Filtra apenas URLs onion
            if '.onion' in absolute_url:
                results.append(absolute_url)
        
        return results

    def _process_page(self, url, html, keywords):
        soup = BeautifulSoup(html, 'html.parser')
        text = soup.get_text().lower()
        results = []
        
        for keyword in keywords:
            keyword_lower = keyword.lower()
            if keyword_lower in text:
                # Encontra o contexto da palavra-chave
                context = self._get_keyword_context(text, keyword_lower)
                
                results.append({
                    'url': url,
                    'keyword': keyword,
                    'context': context,
                    'timestamp': time.time()
                })
        
        return results

    def _get_keyword_context(self, text, keyword, context_chars=50):
        index = text.find(keyword)
        if index == -1:
            return keyword
        
        start = max(0, index - context_chars)
        end = min(len(text), index + len(keyword) + context_chars)
        
        return text[start:end]

    def _extract_links(self, base_url, html):
        soup = BeautifulSoup(html, 'html.parser')
        links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            absolute_url = urljoin(base_url, href)
            
            # Filtra apenas URLs onion e evita duplicatas
            if '.onion' in absolute_url and absolute_url not in self.visited_urls:
                links.append(absolute_url)
        
        return links