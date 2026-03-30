# Facebook Group Research Automation Tool

Autonomous research and lead generation tool for e-commerce service provision using Facebook groups.

## Overview

This tool automates the discovery and analysis of Facebook groups for e-commerce store owners, dropshippers, DTC brand founders, and Amazon FBA sellers. It identifies high-quality groups where store owners are actively discussing problems and seeking help.

## Features

- **Automated Group Discovery**: Searches Facebook for relevant e-commerce groups
- **Quality Auditing**: Evaluates groups based on engagement, spam levels, and discussion quality
- **Pain Point Analysis**: Identifies common problems and challenges discussed by members
- **Lead Generation**: Generates structured reports with actionable insights
- **Safety First**: No automatic joining or messaging - research only

## Installation

### Prerequisites

- Python 3.8+
- Facebook account (for authentication)
- Playwright browsers (installed automatically)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd facebook_group_research
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
playwright install chromium
```

## Configuration

Edit the configuration files in `config/`:

- `settings.yaml` - Main configuration (search keywords, audit criteria, etc.)
- `keywords.yaml` - Keyword lists for search and analysis

### Key Configuration Options

```yaml
# Search keywords
search:
  keywords:
    - "Shopify store owners"
    - "E-commerce dropshipping help"
    - "DTC brand founders"
    - "Amazon FBA sellers support"

# Audit criteria
audit:
  posts_to_check: 10
  min_comments_per_post: 5
  spam_threshold: 0.5  # 50% spam = discard group

# Browser settings
facebook:
  browser:
    headless: false  # Set to true for production
    slow_mo: 100     # Simulates human behavior
```

## Usage

### Basic Usage

Run the complete research workflow:

```bash
python main.py
```

The tool will:
1. Open a browser window for Facebook login (first time only)
2. Search for groups using configured keywords
3. Audit each group for quality and engagement
4. Generate a detailed report in `data/reports/`

### Manual Facebook Login

On first run, a browser window will open. You need to:
1. Log in to your Facebook account
2. Complete any security checks (2FA if enabled)
3. The tool will save your session for future use

**Note**: Your Facebook credentials are never stored - only the browser session.

### Output

The tool generates:
- `data/reports/ecommerce_leads_YYYYMMDD_HHMMSS.md` - Detailed markdown report
- `logs/facebook_research_YYYYMMDD_HHMMSS.log` - Execution logs
- `sessions/facebook_session.json` - Saved browser session (encrypted)

## Report Format

Reports include:

1. **Summary**: Total groups found and research criteria
2. **Top Groups Table**: Sortable table with key metrics
3. **Detailed Analysis**: In-depth analysis of top groups
4. **Methodology**: Explanation of search and audit criteria

### Sample Report Entry

| Group Name | Activity Level | Common Pain Points | Member Count | Quality Score |
|------------|----------------|-------------------|--------------|---------------|
| [Shopify Store Owners Help](https://facebook.com/groups/...) | High - 20+ posts/day | Conversion rate low, shipping delays | 15,234 | 8.5/10 |

## Safety & Privacy

- **No Automatic Actions**: The tool never joins groups or sends messages
- **Session Isolation**: Each run uses isolated browser sessions
- **Rate Limiting**: Built-in delays prevent detection
- **Data Retention**: Session data automatically cleared after 7 days
- **Local Storage**: All data stays on your machine

## Customization

### Adding Search Keywords

Edit `config/keywords.yaml`:

```yaml
search_phrases:
  ecommerce:
    - "WooCommerce store"
    - "online store owner"
    - "digital product seller"
```

### Modifying Audit Criteria

Edit `config/settings.yaml`:

```yaml
audit:
  min_members: 10000  # Increase minimum member count
  spam_threshold: 0.3  # Stricter spam filtering
  pain_point_keywords:
    - "payment issue"
    - "refund problem"
    - "customer complaint"
```

## Troubleshooting

### Common Issues

1. **Login Failed**: Clear session and retry:
   ```bash
   rm -rf sessions/
   ```

2. **Browser Not Found**: Reinstall Playwright:
   ```bash
   playwright install
   ```

3. **Rate Limited**: Facebook may temporarily block automated access. Wait 24 hours and:
   - Increase delays in `settings.yaml`
   - Use `headless: true` mode
   - Reduce `max_groups_per_hour`

### Logs

Check `logs/` directory for detailed execution logs. Enable debug mode in code for more verbose logging.

## Development

### Project Structure

```
facebook_group_research/
├── src/
│   ├── browser/          # Playwright automation
│   ├── analysis/         # Quality auditing
│   ├── reporting/        # Report generation
│   └── utils/           # Utilities and config
├── config/              # Configuration files
├── data/               # Output data and reports
├── tests/              # Test suite
└── main.py            # Entry point
```

### Running Tests

```bash
pytest tests/
```

### Adding New Features

1. Create new module in appropriate `src/` subdirectory
2. Update configuration as needed
3. Add tests in `tests/`
4. Update `main.py` to integrate new functionality

## Legal & Ethical Considerations

- **Terms of Service**: Use in compliance with Facebook's Terms of Service
- **Rate Limiting**: Respect Facebook's rate limits to avoid account restrictions
- **Data Usage**: Use collected data ethically and in compliance with privacy laws
- **Transparency**: Be transparent about automated data collection if required

## Disclaimer

This tool is for research purposes only. Users are responsible for:
- Complying with Facebook's Terms of Service
- Respecting group rules and privacy
- Using collected data ethically and legally
- Not spamming or harassing group members

The developers are not responsible for any misuse or violations of terms of service.

## Support

For issues and feature requests:
1. Check the troubleshooting section
2. Review logs in `logs/` directory
3. Open an issue on GitHub

## License

[Specify your license here]

---

*Built for e-commerce service providers and lead generation professionals*