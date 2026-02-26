#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
PARSER V7.1 - Поиск форумов для обмена жильём на время отпуска
================================================================================

📋 УСТАНОВКА ЗАВИСИМОСТЕЙ:
   uv run python parser.py  — скрипт сам проверит и установит всё нужное

📁 ФАЙЛЫ:
   - parser.py      — этот скрипт
   - config.ini     — настройки (создаётся автоматически)
   - results.txt    — результаты парсинга
   - parser.log     — лог работы

================================================================================
"""

# =============================================================================
# ⚠️  ВАЖНО: Сначала импорты, потом код!
# =============================================================================
import os
import sys
import time
import random
import logging
import configparser
import asyncio
import subprocess
import importlib.util          # ← Нужен для проверки зависимостей
from pathlib import Path
from typing import Set, List, Tuple
from urllib.parse import urlparse, urlunparse

# =============================================================================
# Проверка и установка зависимостей (вызывается после импортов)
# =============================================================================
def check_and_install_dependencies():
    """
    Проверяет наличие необходимых пакетов и устанавливает их если нет.
    """
    print("=" * 80)
    print("ПРОВЕРКА ЗАВИСИМОСТЕЙ")
    print("=" * 80)
    
    required_packages = {
        'playwright': 'playwright',
        'bs4': 'beautifulsoup4'
    }
    
    missing_packages = []
    
    for import_name, package_name in required_packages.items():
        spec = importlib.util.find_spec(import_name)
        if spec is None:
            missing_packages.append(package_name)
            print(f"❌ Не найдено: {package_name}")
        else:
            print(f"✅ Найдено: {package_name}")
    
    if missing_packages:
        print("\n⚠️  Обнаружены отсутствующие зависимости!")
        print("🔄 Попытка автоматической установки...\n")
        
        try:
            # Установка через uv pip или обычный pip
            cmd = [sys.executable, '-m', 'pip', 'install'] + missing_packages
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            print("✅ Зависимости успешно установлены!")
            
        except subprocess.CalledProcessError as e:
            print("❌ Ошибка при установке зависимостей!")
            print(f"Код ошибки: {e.returncode}")
            print(f"Вывод: {e.stderr}")
            print("\n📋 Попробуйте установить вручную:")
            print("   uv pip install playwright beautifulsoup4")
            print("   uv run playwright install chromium")
            sys.exit(1)
    else:
        print("\n✅ Все зависимости установлены!")
    
    # Проверка браузеров Playwright
    print("\n" + "=" * 80)
    print("ПРОВЕРКА БРАУЗЕРОВ PLAYWRIGHT")
    print("=" * 80)
    
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            print("✅ Playwright инициализирован")
    except Exception as e:
        error_msg = str(e)
        if "executable" in error_msg.lower() or "browser" in error_msg.lower():
            print("❌ Браузеры Playwright не установлены!")
            print("\n📋 Установите браузеры командой:")
            print("   uv run playwright install chromium")
            sys.exit(1)
        else:
            print(f"⚠️  Предупреждение Playwright: {e}")
    
    print("\n" + "=" * 80)
    print("✅ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")
    print("=" * 80)
    print()

# Запускаем проверку ПОСЛЕ того, как все импорты загружены
check_and_install_dependencies()

# =============================================================================
# Импорты сторонних библиотек (после проверки зависимостей)
# =============================================================================
from playwright.async_api import async_playwright, Page, BrowserContext
from bs4 import BeautifulSoup

# =============================================================================
# Дальше идёт остальной код скрипта (без изменений)...
# =============================================================================

# --- Конфигурация логирования ---
def setup_logging(log_file: str, level: str) -> logging.Logger:
    logger = logging.getLogger("ForumParser")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.handlers.clear()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger

# --- Утилиты для работы с URL ---
def extract_domain(url: str) -> str:
    """
    Извлекает домен из URL в формате: https://domain.com
    Примеры:
        https://forum.littleone.ru/showthread.php?t=123 -> https://forum.littleone.ru
        http://sub.example.com/page -> http://sub.example.com
    """
    try:
        parsed = urlparse(url)
        # Собираем обратно только схему и netloc (домен)
        domain = urlunparse((parsed.scheme, parsed.netloc, '', '', '', ''))
        return domain.lower().rstrip('/')
    except Exception:
        return url.lower().strip('/')

def normalize_domain(domain: str) -> str:
    """
    Убирает www. для корректного сравнения доменов
    """
    parsed = urlparse(domain)
    netloc = parsed.netloc.lstrip('www.')
    return urlunparse((parsed.scheme, netloc, '', '', '', '')).lower()

# --- Проверка на капчу ---
async def check_captcha(page: Page, logger: logging.Logger) -> Tuple[bool, str]:
    title = await page.title()
    title_lower = title.lower()
    
    captcha_keywords = ["captcha", "робот", "подтвердите", "verify", "unusual traffic", "security check"]
    for keyword in captcha_keywords:
        if keyword in title_lower:
            return True, "title"
    
    captcha_selectors = [
        'input[type="text"][placeholder*="код"]', 'input[name="capcha"]',
        'iframe[src*="captcha"]', 'div.captcha', '#captcha', '.captcha',
        'input[aria-label*="captcha"]', '#recaptcha', '.g-recaptcha'
    ]
    
    for selector in captcha_selectors:
        try:
            element = await page.query_selector(selector)
            if element:
                return True, "element"
        except:
            pass
    
    try:
        search_form = await page.query_selector('input[type="text"][name*="text"]')
        if search_form:
            return False, ""
    except:
        pass
    
    content = await page.content()
    if len(content) < 5000:
        return True, "empty"
    
    return False, ""

# --- Классы для поисковиков ---
class SearchEngine:
    def __init__(self, context: BrowserContext, logger: logging.Logger, 
                 delay_min: float, delay_max: float, captcha_timeout: int,
                 start_page: int, depth: int, log_dir: Path):
        self.context = context
        self.logger = logger
        self.delay_min = delay_min
        self.delay_max = delay_max
        self.captcha_timeout = captcha_timeout
        self.start_page = start_page  # Номер начальной страницы
        self.depth = depth  # Количество страниц для обработки
        self.log_dir = log_dir  # Сохраняем путь к папке логов


    async def get_url(self, query: str, page: int) -> str:
        raise NotImplementedError

    async def parse_results(self, page: Page) -> List[str]:
        try:
            await page.wait_for_selector('a[href^="http"]', timeout=15000)
        except Exception as e:
            self.logger.warning(f"Таймаут ожидания ссылок: {e}")
            return []

        links = await page.evaluate("""() => {
            return Array.from(document.querySelectorAll('a[href^="http"]'))
                .map(a => a.href)
                .filter(h => h.length > 15);
        }""")
        return links

    async def wait_for_captcha_solve(self, page: Page, page_num: int) -> bool:
        self.logger.warning("=" * 60)
        self.logger.warning("ОБНАРУЖЕНА КАПЧА! Решите её в открывшемся браузере.")
        self.logger.warning(f"Время на решение: {self.captcha_timeout} секунд")
        self.logger.warning("=" * 60)
        # Сохраняем скриншот капчи в папку log/
        screenshot_path = self.log_dir / f"captcha_page_{page_num}.png"
        try:
            await page.screenshot(path=str(screenshot_path), full_page=True)
            self.logger.info(f"Скриншот капчи сохранён: {screenshot_path}")
        except Exception as e:
            self.logger.error(f"Не удалось сделать скриншот: {e}")
            screenshot_path = None  # Если не удалось сохранить, нечего удалять
        
        elapsed = 0
        check_interval = 10
        
        while elapsed < self.captcha_timeout:
            await asyncio.sleep(check_interval)
            elapsed += check_interval
            remaining = self.captcha_timeout - elapsed
            
            is_captcha, _ = await check_captcha(page, self.logger)
            if not is_captcha:
                self.logger.info(f"✓ Капча решена через {elapsed} секунд!")
                # Удаляем скриншот если капча решена
                if screenshot_path and screenshot_path.exists():
                    try:
                        screenshot_path.unlink()  # Path.unlink() вместо os.remove()
                        self.logger.debug(f"🗑️ Удалён скриншот: {screenshot_path.name}")
                    except Exception as e:
                        self.logger.warning(f"Не удалось удалить скриншот: {e}")
                return True
            self.logger.info(f"⏳ Капча активна. Осталось: {remaining} сек...")
        
        # Финальная проверка
        is_captcha, _ = await check_captcha(page, self.logger)
        if not is_captcha:
            self.logger.info(f"✓ Капча решена на последней проверке!")
            # Удаляем скриншот если капча решена
            if screenshot_path and screenshot_path.exists():
                try:
                    screenshot_path.unlink()
                    self.logger.debug(f"🗑️ Удалён скриншот: {screenshot_path}")
                except Exception as e:
                    self.logger.warning(f"Не удалось удалить скриншот: {e}")
            return True
        
        self.logger.error("✗ Время истекло. Пропуск страницы.")
        return False

    async def search(self, query: str) -> List[str]:
        """
        Обрабатывает страницы от start_page до start_page + depth
        """
        results = []
        browser_page = await self.context.new_page()
        
        await browser_page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3] });
            Object.defineProperty(navigator, 'languages', { get: () => ['ru-RU', 'ru'] });
        """)

        # Вычисляем диапазон страниц
        end_page = self.start_page + self.depth
        
        try:
            for i in range(self.start_page, end_page):
                # Отображаем реальный номер страницы (человеко-понятный)
                page_display = i + 1
                self.logger.info(f"Запрос страницы {page_display}/{end_page} (индекс {i}) для: {query}")
                
                try:
                    url = await self.get_url(query, i)
                    response = await browser_page.goto(url, wait_until="domcontentloaded", timeout=40000)
                    
                    if response and response.status != 200:
                        self.logger.warning(f"HTTP статус {response.status}.")
                        await browser_page.screenshot(path=str(self.log_dir / f"error_status_{i}.png"))
                    
                    await asyncio.sleep(3)
                    
                    is_captcha, captcha_type = await check_captcha(browser_page, self.logger)
                    
                    if is_captcha:
                        self.logger.warning(f"Тип капчи: {captcha_type}")
                        solved = await self.wait_for_captcha_solve(browser_page, i)
                        if not solved:
                            break
                        is_captcha, _ = await check_captcha(browser_page, self.logger)
                        if is_captcha:
                            continue
                    
                    title = await browser_page.title()
                    self.logger.info(f"Заголовок: {title}")
                    
                    raw_links = await self.parse_results(browser_page)
                    self.logger.info(f"Сырых ссылок: {len(raw_links)}")
                    
                    if len(raw_links) < 5:
                        await browser_page.screenshot(path=str(self.log_dir / f"debug_page_{i}.png"), full_page=True)

                    clean_links = []
                    for link in raw_links:
                        domain = urlparse(link).netloc
                        if not any(x in domain for x in ['google', 'yandex', 'duckduck', 'mail.ru', 'rambler']):
                            clean_links.append(link)
                            
                    self.logger.info(f"Очищено ссылок: {len(clean_links)}")
                    results.extend(clean_links)
                    
                    # Задержка между страницами
                    if i < end_page - 1:
                        await asyncio.sleep(random.uniform(self.delay_min, self.delay_max))
                        
                except Exception as e:
                    self.logger.error(f"Ошибка: {e}")
                    try:
                        await browser_page.screenshot(path=str(self.log_dir / f"error_exception_{i}.png"))
                    except: pass
                    continue
        finally:
            await browser_page.close()
            
        return results

class GoogleSearch(SearchEngine):
    async def get_url(self, query: str, page: int) -> str:
        # Google: start=0, start=10, start=20...
        start = page * 10
        return f"https://www.google.com/search?q={query}&start={start}&hl=ru&gl=ru"

class YandexSearch(SearchEngine):
    async def get_url(self, query: str, page: int) -> str:
        # Yandex: p=0, p=1, p=2...
        return f"https://yandex.ru/search/?text={query}&p={page}&lr=213"

class DuckDuckGoSearch(SearchEngine):
    async def get_url(self, query: str, page: int) -> str:
        """
        DuckDuckGo HTML-версия с пагинацией через s=
        s=0 (стр 1), s=10 (стр 2), s=20 (стр 3) и т.д.
        """
        s = page * 10
        # Используем HTML-версию для стабильного парсинга
        return f"https://duckduckgo.com/html/?q={query}&s={s}&kp=ru-ru"

    async def parse_results(self, page: Page) -> List[str]:
        """
        Парсинг результатов DuckDuckGo HTML-версии
        Селекторы проверены на актуальной версии DDG
        """
        try:
            # Ждём появления результатов (несколько вариантов селекторов)
            await page.wait_for_selector(
                '.result__a, .result__title a, a.result__url, .results a[href^="http"]',
                timeout=10000
            )
        except Exception as e:
            self.logger.warning(f"DDG: таймаут ожидания ссылок: {e}")
            # Сохраняем скриншот для отладки
            await page.screenshot(path=str(self.log_dir / "ddg_no_results.png"), full_page=True)
            self.logger.warning("Скриншот сохранён: ddg_no_results.png")
            return []

        links = await page.evaluate("""() => {
            const results = [];
            
            // Селекторы для HTML-версии DuckDuckGo (проверенные)
            const selectors = [
                'a.result__a',
                '.result__title a',
                'h2.result__title a',
                '.result__body a',
                '.results .result a[href^="http"]'
            ];
            
            for (const selector of selectors) {
                document.querySelectorAll(selector).forEach(a => {
                    const href = a.href;
                    // Фильтруем: только внешние ссылки, не DuckDuckGo
                    if (href && 
                        href.length > 15 && 
                        !href.includes('duckduckgo.com') &&
                        !href.includes('/?q=') &&
                        !href.startsWith('javascript:')) {
                        results.push(href);
                    }
                });
            }
            
            // Убираем дубликаты
            return [...new Set(results)];
        }""")
        
        self.logger.info(f"DDG: найдено ссылок через evaluate: {len(links)}")
        return links

    async def search(self, query: str) -> List[str]:
        """
        Переопределяем search для DuckDuckGo с кнопкой Next
        """
        results = []
        browser_page = await self.context.new_page()
        
        await browser_page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3] });
            Object.defineProperty(navigator, 'languages', { get: () => ['ru-RU', 'ru'] });
        """)

        end_page = self.start_page + self.depth
        
        try:
            for i in range(self.start_page, end_page):
                page_display = i + 1
                self.logger.info(f"DDG: Запрос страницы {page_display}/{end_page} (индекс {i}) для: {query}")
                
                try:
                    # Переход на страницу
                    url = await self.get_url(query, i)
                    self.logger.debug(f"DDG URL: {url}")
                    
                    response = await browser_page.goto(url, wait_until="domcontentloaded", timeout=40000)
                    
                    if response and response.status != 200:
                        self.logger.warning(f"DDG: HTTP статус {response.status}.")
                        await browser_page.screenshot(path=str(self.log_dir / f"ddg_error_status_{i}.png"))
                    
                    # Даём время на загрузку JS и редиректы
                    await asyncio.sleep(3)
                    
                    # Проверка на капчу
                    is_captcha, captcha_type = await check_captcha(browser_page, self.logger)
                    
                    if is_captcha:
                        self.logger.warning(f"DDG: Тип капчи: {captcha_type}")
                        solved = await self.wait_for_captcha_solve(browser_page, i)
                        if not solved:
                            break
                        is_captcha, _ = await check_captcha(browser_page, self.logger)
                        if is_captcha:
                            continue
                    
                    # Получаем заголовок для отладки
                    title = await browser_page.title()
                    self.logger.info(f"DDG: Заголовок страницы: {title}")
                    
                    # Сохраняем скриншот первой страницы для отладки
                    if i == self.start_page:
                        await browser_page.screenshot(path=str(self.log_dir / "ddg_first_page.png"), full_page=True)
                        self.logger.info("DDG: Скриншот первой страницы: ddg_first_page.png")
                    
                    # Парсинг результатов
                    raw_links = await self.parse_results(browser_page)
                    self.logger.info(f"DDG: Сырых ссылок: {len(raw_links)}")
                    
                    if len(raw_links) < 5:
                        await browser_page.screenshot(path=str(self.log_dir / f"ddg_debug_page_{i}.png"), full_page=True)
                        self.logger.warning(f"DDG: Мало ссылок ({len(raw_links)}), скриншот: ddg_debug_page_{i}.png")

                    # Очистка от доменов поисковиков
                    clean_links = []
                    for link in raw_links:
                        domain = urlparse(link).netloc
                        if not any(x in domain for x in ['google', 'yandex', 'duckduck', 'mail.ru', 'rambler']):
                            clean_links.append(link)
                            
                    self.logger.info(f"DDG: Очищено ссылок: {len(clean_links)}")
                    results.extend(clean_links)
                    
                    # Переход на следующую страницу через кнопку Next
                    if i < end_page - 1:
                        self.logger.info("DDG: Попытка перехода на следующую страницу...")
                        
                        try:
                            # Ищем кнопку Next (несколько вариантов)
                            next_button = await browser_page.query_selector(
                                'input[type="submit"][value="Next"], '
                                'input[type="submit"][value="next"], '
                                '.nav-link--next, '
                                'a[href*="s="][rel="next"]'
                            )
                            
                            if next_button:
                                self.logger.info("DDG: Кнопка Next найдена, нажимаем...")
                                await next_button.click()
                                await browser_page.wait_for_load_state("domcontentloaded", timeout=10000)
                                await asyncio.sleep(2)
                            else:
                                self.logger.info("DDG: Кнопка Next не найдена, переход через URL")
                        except Exception as e:
                            self.logger.warning(f"DDG: Ошибка кнопки Next: {e}")
                        
                        # Задержка между страницами
                        await asyncio.sleep(random.uniform(self.delay_min, self.delay_max))
                        
                except Exception as e:
                    self.logger.error(f"DDG: Ошибка: {e}")
                    try:
                        await browser_page.screenshot(path=str(self.log_dir / f"ddg_error_exception_{i}.png"))
                    except: pass
                    continue
        finally:
            await browser_page.close()
            
        return results

# --- Валидация сайта ---
def is_excluded(domain: str, excluded_domains: Set[str]) -> bool:
    """
    Проверяет, есть ли домен в списке исключений.
    Сравнивает без учета www. и регистра.
    """
    normalized = normalize_domain(domain)
    # Проверяем точное совпадение
    if normalized in excluded_domains:
        return True
    # Проверяем совпадение без схемы (для удобства в конфиге)
    domain_no_scheme = normalized.replace('https://', '').replace('http://', '')
    if domain_no_scheme in excluded_domains:
        return True
    return False

def is_forum_site(url: str, excluded_domains: Set[str]) -> Tuple[bool, str]:
    """
    Проверяет, является ли сайт форумом и не в списке исключений.
    Возвращает (is_valid, reason)
    """
    domain = extract_domain(url)
    
    # 1. Проверка исключений
    if is_excluded(domain, excluded_domains):
        return False, f"Исключён домен: {domain}"
    
    forum_keywords = ['forum', 'board', 'topic', 'community', 'club', 'bb', 
                    'форум', 'клуб', 'сообщество', 'phpbb', 'xenforo', 'vbulletin']
    anti_keywords = ['market', 'shop', 'store', 'агентство', 'недвижимость']
    
    url_lower = url.lower()
    
    # 2. Проверка на коммерческие ключевые слова
    for keyword in anti_keywords:
        if keyword in url_lower:
            return False, f"Коммерческий сайт: {keyword}"
    
    # 3. Проверка на ключевые слова форума
    for keyword in forum_keywords:
        if keyword in url_lower:
            return True, "Найдено ключевое слово форума"
    
    # 4. Проверка домена на наличие 'forum'
    if 'forum' in urlparse(url).netloc:
        return True, "Домен содержит 'forum'"
    
    return False, "Не определено как форум"

# --- Работа с файлами ---
def load_existing_domains(filepath: str) -> Set[str]:
    """Загружает уже сохранённые домены из файла результатов"""
    if not os.path.exists(filepath):
        return set()
    domains = set()
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            url = line.strip()
            if url:
                domains.add(normalize_domain(extract_domain(url)))
    return domains

def save_new_results(filepath: str, new_links: Set[str], engine_name: str = "", query: str = ""):
    with open(filepath, 'a', encoding='utf-8') as f:
        # Добавляем заголовок с информацией о поисковике и запросе
        if engine_name or query:
            f.write(f"\n# {'=' * 60}\n")
            f.write(f"# Поисковик: {engine_name}\n")
            f.write(f"# Запрос: {query}\n")
            f.write(f"# Дата: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# {'=' * 60}\n")
        
        # Записываем ссылки
        for link in new_links:
            f.write(link + '\n')

def load_exclusions(config: configparser.ConfigParser) -> Set[str]:
    """Загружает список исключений из конфига"""
    exclusions = set()
    # Читаем из секции EXCLUSIONS параметр exclude_domains
    raw_exclusions = config.get('EXCLUSIONS', 'exclude_domains', fallback='')
    for item in raw_exclusions.split(','):
        domain = item.strip().lower()
        if domain:
            # Нормализуем: добавляем схему если нет
            if not domain.startswith('http'):
                domain = 'https://' + domain.lstrip('/')
            exclusions.add(normalize_domain(domain))
            # Также добавляем вариант без схемы для гибкости
            exclusions.add(domain.replace('https://', '').replace('http://', '').rstrip('/'))
    return exclusions

# --- Основная логика ---
async def main_async():
    base_dir = Path(os.getcwd())
    config_path = base_dir / 'config.ini'
    # Создаём директорию для логов и скриншотов
    log_dir = base_dir / 'log'
    log_dir.mkdir(exist_ok=True)  # Создаёт папку, если её нет
    
    if not config_path.exists():
        print(f"Ошибка: Файл {config_path} не найден."); sys.exit(1)

    config = configparser.ConfigParser()
    config.read(config_path, encoding='utf-8')

    log_file = log_dir / config.get('GENERAL', 'log_file', fallback='parser.log')
    result_file = base_dir / config.get('GENERAL', 'result_file', fallback='results.txt')
    log_level = config.get('GENERAL', 'log_level', fallback='INFO')
    
    engine_id = config.getint('SEARCH', 'engine_id', fallback=2)
    start_page = config.getint('SEARCH', 'start_page', fallback=0)  # НОВАЯ НАСТРОЙКА
    depth = config.getint('SEARCH', 'depth_pages', fallback=10)
    delay_min = config.getfloat('SEARCH', 'request_delay_min', fallback=3.0)
    delay_max = config.getfloat('SEARCH', 'request_delay_max', fallback=7.0)
    captcha_timeout = config.getint('SEARCH', 'captcha_timeout', fallback=180)
    
    headless = config.getboolean('BROWSER', 'headless', fallback=False)
    vp_width = config.getint('BROWSER', 'viewport_width', fallback=1280)
    vp_height = config.getint('BROWSER', 'viewport_height', fallback=720)
    
    # Попытка загрузить запросы из файла queries.txt
    queries_file = base_dir / 'queries.txt'
    if queries_file.exists():
        print(f"✅ Загрузка запросов из файла: {queries_file}")
        with open(queries_file, 'r', encoding='utf-8') as f:
            queries = [line.strip() for line in f 
                      if line.strip() and not line.strip().startswith('#')]
        print(f"✅ Загружено {len(queries)} запросов из файла")
    else:
        # Фолбэк на config.ini
        print("⚠️  Файл queries.txt не найден, загрузка из config.ini")
        raw_queries = config.get('QUERIES', 'query_list', fallback='')
        raw_queries = raw_queries.replace('\n', ' ').replace('\r', '')
        queries = [q.strip() for q in raw_queries.split(',') if q.strip()]
        print(f"✅ Загружено {len(queries)} запросов из config.ini")
    
    if not queries:
        print("❌ Ошибка: Список запросов пуст!")
        sys.exit(1)

    # Загрузка исключений
    excluded_domains = load_exclusions(config)
    logger = setup_logging(str(log_file), log_level)
    logger.info("=== Запуск парсера (Playwright v6.0) ===")
    logger.info(f"Загружено исключений: {len(excluded_domains)}")
    
    engine_names = {1: 'Google', 2: 'Yandex', 3: 'DuckDuckGo'}
    logger.info(f"Поисковик: {engine_names.get(engine_id, 'Unknown')}")
    logger.info(f"Режим: {'Headless' if headless else 'Visible'}")
    logger.info(f"Таймаут капчи: {captcha_timeout} сек")
    logger.info(f"Стартовая страница: {start_page} (обработка страниц {start_page + 1}-{start_page + depth})")

    # Загружаем УЖЕ СОХРАНЁННЫЕ ДОМЕНЫ
    existing_domains = load_existing_domains(str(result_file))
    logger.info(f"Уникальных доменов в базе: {len(existing_domains)}")

    new_links_found = set()
    new_domains_found = set()

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=headless,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage', '--no-sandbox', '--disable-setuid-sandbox',
                '--disable-features=IsolateOrigins,site-per-process',
                '--disable-site-isolation-trials'
            ]
        )
        
        context = await browser.new_context(
            viewport={'width': vp_width, 'height': vp_height},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='ru-RU', timezone_id='Europe/Moscow',
            geolocation={'latitude': 55.75, 'longitude': 37.61}
        )
        
        await context.route("**/*.{png,jpg,jpeg,svg,woff,woff2}", lambda route: route.abort())

        if engine_id == 1:
            engine = GoogleSearch(context, logger, delay_min, delay_max, captcha_timeout, start_page, depth, log_dir)
        elif engine_id == 2:
            engine = YandexSearch(context, logger, delay_min, delay_max, captcha_timeout, start_page, depth, log_dir)
        elif engine_id == 3:
            engine = DuckDuckGoSearch(context, logger, delay_min, delay_max, captcha_timeout, start_page, depth, log_dir)
        else: logger.error("Неверный ID поисковика."); await browser.close(); sys.exit(1)

        try:
            for i, query in enumerate(queries, 1):
                logger.info(f"{'=' * 60}")
                logger.info(f"ЗАПРОС {i}/{len(queries)}: '{query}'")
                logger.info(f"{'=' * 60}")
                try:
                    results = await engine.search(query)
                    query_links = set()  # Ссылки для текущего запроса
                    
                    for link in results:
                        domain = extract_domain(link)
                        normalized = normalize_domain(domain)
                        
                        if normalized in existing_domains:
                            logger.debug(f"[SKIP] Домен уже в базе: {domain}")
                            continue
                        
                        if normalized in new_domains_found:
                            logger.debug(f"[SKIP] Домен уже обработан в сессии: {domain}")
                            continue
                        
                        is_valid, reason = is_forum_site(link, excluded_domains)
                        
                        if not is_valid:
                            logger.debug(f"[SKIP] {domain} — {reason}")
                            continue
                        
                        query_links.add(link)
                        new_domains_found.add(normalized)
                        logger.info(f"[OK] {link} ({reason})")
                    
                    # Сохраняем ссылки после каждого запроса с комментарием
                    if query_links:
                        save_new_results(str(result_file), query_links, engine_names.get(engine_id, "Unknown"), query)
                        new_links_found.update(query_links)
                                           
                except Exception as e:
                    logger.error(f"Ошибка запроса: {e}")
                    continue
                    
                if i < len(queries):
                    await asyncio.sleep(random.uniform(delay_min, delay_max))
        finally:
            await browser.close()
    if new_links_found:
        # Передаём имя поисковика и последний запрос для записи в файл
        logger.info(f"=== Финиш. Добавлено {len(new_links_found)} ссылок с {len(new_domains_found)} уникальных доменов. ===")
        logger.info(f"Файл результатов: {result_file}")
    else:
        logger.info("=== Финиш. Новых доменов не найдено. ===")

def main():
    try: asyncio.run(main_async())
    except KeyboardInterrupt: print("\nОстановлено пользователем."); sys.exit(0)

if __name__ == '__main__':
    main()