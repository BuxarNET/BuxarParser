# 🔄 BuxarParser

[🇷🇺 Русский](README.md) | [🇬🇧 English](README_ENG.md)

> **BuxarParser** is a universal asynchronous parser for collecting data from search engines. 
> This tool is designed to automate web search, filtering, and structuring with support for bypassing basic protections and flexible configuration for any task.

## ✨ Features

### 🔍 Search & Parsing
- **Multi-Engine Support**: Works with Google, Yandex, and DuckDuckGo (configurable).
- **Flexible Pagination**: Configure starting page (`start_page`) and search depth (`depth_pages`) for batch processing.
- **Smart Queue**: Processes search queries from an external `queries.txt` file with comment support.
- **Browser Modes**: Run in visible mode (for manual CAPTCHA solving) or headless background mode.

### 🛡️ Bypass & Protection
- **Interactive CAPTCHA Handling**: When a CAPTCHA is detected, the script pauses and waits for manual user input in the visible browser.
- **Anti-Detection**: Emulates real user behavior, rotates User-Agents, and disables automation flags.
- **Randomization**: Configurable random delays between requests to mimic human browsing patterns.

### 🗄️ Data Processing
- **Deduplication**: Automatic uniqueness check by domain (prevents duplicates from different pages).
- **Filtering**: Exclude unwanted domains (social networks, classifieds, commercial sites) via blacklist.
- **Result Conversion**: Built-in `convert_to_html.py` module to transform text link lists into a convenient HTML report (`results.html`).
- **Commented Output**: Results are saved with metadata (search engine, query, date) as comments.

### ⚙️ Logging & Debugging
- **Isolated Storage**: All logs, error screenshots, and CAPTCHA images are automatically saved to the `log/` folder, keeping the working directory clean.
- **Auto-Cleanup**: Screenshots of solved CAPTCHAs are automatically deleted; only those requiring intervention or causing errors are retained.

---

## ⚙️ Configuration (config.ini)

All settings are managed in the `config.ini` file.

### Section `[GENERAL]`
| Parameter | Default | Description |
|-----------|---------|-------------|
| `result_file` | `results.txt` | Output file name for found links |
| `log_file` | `parser.log` | Log file name (saved to `log/` folder) |
| `log_level` | `INFO` | Log verbosity: `DEBUG`, `INFO`, `WARNING`, `ERROR` |

### Section `[SEARCH]`
| Parameter | Default | Description |
|-----------|---------|-------------|
| `engine_id` | `2` | Search engine: `1` - Google, `2` - Yandex, `3` - DuckDuckGo |
| `start_page` | `0` | Starting page number for parsing (0 = first results page) |
| `depth_pages` | `10` | Number of results pages to process per query |
| `request_delay_min` | `4.0` | Minimum delay between requests (seconds) |
| `request_delay_max` | `8.0` | Maximum delay between requests (seconds) |
| `captcha_timeout` | `180` | Time to wait for manual CAPTCHA solving (seconds) |

### Section `[BROWSER]`
| Parameter | Default | Description |
|-----------|---------|-------------|
| `headless` | `false` | Headless browser mode. `false` = visible (for CAPTCHA), `true` = background |
| `viewport_width` | `1280` | Browser window width |
| `viewport_height` | `720` | Browser window height |

### Section `[EXCLUSIONS]`
| Parameter | Description |
|-----------|-------------|
| `exclude_domains` | Comma-separated list of domains to exclude from results (social networks, spam, commercial sites) |

> 💡 **Tip**: Search queries are stored in `queries.txt` (one per line). This allows easy semantic management without editing the config file.

---

## 📁 Project Structure

```text
.
├── src/                          # Source code and working files
│   ├── log/                      # Auto-created folder for logs
│   │   ├── parser.log            # Application log file
│   │   ├── captcha_page_*.png    # CAPTCHA screenshots (for debugging)
│   │   └── error_*.png           # Error screenshots
│   ├── config.ini                # Main configuration file
│   ├── convert_to_html.py        # HTML conversion script for results
│   ├── parser.py                 # Main parser executable
│   ├── queries.txt               # List of search queries
│   ├── results.html              # HTML-formatted results (after conversion)
│   └── results.txt               # Raw results (link list)
├── README.md                     # Documentation (RU)
├── README_ENG.md                 # Documentation (EN)
└── requirements.txt              # Python dependencies
```

---

## 🚀 Installation & Usage

This project uses the modern **uv** package manager for fast dependency installation and environment isolation.

### 1. Install `uv`
If you don't have `uv` installed yet, run one of these commands:

```bash
# For Linux/macOS (via curl)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or via pip
pip install uv
```

### 2. Clone the Repository
```bash
git clone <REPOSITORY_URL>
cd BuxarParser
```

### 3. Create Virtual Environment
```bash
# Create isolated environment in .venv folder
uv venv
```

### 4. Activate Environment
```bash
# Linux/macOS
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### 5. Install Dependencies
```bash
# After activating the environment, install packages
uv pip install -r requirements.txt
```

### 6. Install Playwright Browsers
The parser uses the Chromium browser engine. Install it with:

```bash
# Important: run via uv run or in activated environment
uv run playwright install chromium
```

### 7. First Run
```bash
# In activated environment:
python src/parser.py

# Or without activation:
uv run python src/parser.py
```

> ⚠️ **Important**: On first run, ensure `headless = false` in `config.ini` so you can see the browser and solve CAPTCHAs if needed.

### 8. Convert Results (Optional)
After parsing completes, you can convert the text `results.txt` file into a nice HTML report:

```bash
uv run python src/convert_to_html.py
```
The `results.html` file will appear in the `src/` folder.

---

## 💖 Donations

If BuxarParser is useful to you, please support development:

### Cryptocurrency
- **Bitcoin**: `bc1q5nq5046gxcng03el66vxswunfz7a7m0k658wkj`
- **Ethereum**: `0xbdAbB06907A69f8814DcF2Cc3a84Ef23ba3f9b00`
- **BNB**: `0xbdAbB06907A69f8814DcF2Cc3a84Ef23ba3f9b00`
- **USDT ERC20**: `0xbdAbB06907A69f8814DcF2Cc3a84Ef23ba3f9b00`
- **USDT TRC20**: `TYXzhFkVMovxXa8CRPyrGV78S7aC79WUFd`
- **TRON**: `TYXzhFkVMovxXa8CRPyrGV78S7aC79WUFd`

### Russia
- **YooMoney**: [https://yoomoney.ru/to/4100173831748](https://yoomoney.ru/to/4100173831748)

### International Transfers
- **Paysera**: Account Number: `EVP8610001034598`

> Your support helps maintain and improve this project!

---

## ⚠️ Important Notes

1.  **Terms of Service**: Google and Yandex prohibit automated data collection. Use the parser responsibly.
2.  **CAPTCHA**: Frequent requests may require manual CAPTCHA solving. Increase `captcha_timeout` or use `headless = false`.
3.  **Rate Limiting**: Too many rapid requests may temporarily block your IP. Use delays (`request_delay_min/max`).

---

## 🤝 Contributing

1.  Fork the repository
2.  Create your feature branch (`git checkout -b feature/AmazingFeature`)
3.  Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4.  Push to the branch (`git push origin feature/AmazingFeature`)
5.  Open a Pull Request

---

## 📄 License

MIT License. See the `LICENSE` file for details.