"""
Facebook group navigation and discovery
"""

import asyncio
import re
from typing import List, Optional, Dict, Any
from urllib.parse import urljoin, urlparse
from playwright.async_api import BrowserContext, Page, Locator

from utils.config import Config
from utils.logger import LogMixin


class GroupNavigator(LogMixin):
    """Navigate Facebook groups and discover relevant groups"""

    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.base_url = config.get("facebook.base_url")
        self.groups_url = config.get("facebook.groups_url")

    async def discover_groups(self, context: BrowserContext) -> List[str]:
        """
        Discover Facebook groups based on search keywords

        Args:
            context: Authenticated browser context

        Returns:
            List of group URLs
        """
        self.logger.info("Discovering Facebook groups")

        page = await context.new_page()
        group_urls = []

        try:
            # Navigate to Facebook groups
            await page.goto(self.groups_url, wait_until="networkidle")
            await asyncio.sleep(2)  # Wait for page to load

            # Search for each keyword
            keywords = self.config.get("search.keywords", [])
            for keyword in keywords:
                self.logger.info(f"Searching for groups with keyword: '{keyword}'")

                # Enter search term
                search_box = page.locator("input[placeholder='Search groups']")
                if await search_box.count() > 0:
                    await search_box.fill(keyword)
                    await search_box.press("Enter")
                    await asyncio.sleep(3)  # Wait for search results

                    # Extract group URLs from search results
                    urls = await self._extract_group_urls_from_search(page)
                    group_urls.extend(urls)

                    # Clear search for next keyword
                    await search_box.fill("")
                    await asyncio.sleep(1)

            # Remove duplicates
            group_urls = list(set(group_urls))

            # Filter groups based on criteria
            filtered_urls = await self._filter_groups(context, group_urls)

            self.logger.info(f"Found {len(filtered_urls)} groups after filtering")
            return filtered_urls

        except Exception as e:
            self.logger.error(f"Error discovering groups: {str(e)}")
            return []
        finally:
            await page.close()

    async def _extract_group_urls_from_search(self, page: Page) -> List[str]:
        """
        Extract group URLs from search results page

        Args:
            page: Playwright page object

        Returns:
            List of group URLs
        """
        urls = []

        try:
            # Look for group links in search results
            group_links = page.locator("a[href*='/groups/']")

            count = await group_links.count()
            self.logger.debug(f"Found {count} potential group links")

            for i in range(min(count, 20)):  # Limit to first 20 results
                link = group_links.nth(i)
                href = await link.get_attribute("href")

                if href and "/groups/" in href:
                    # Convert to absolute URL
                    full_url = urljoin(self.base_url, href)

                    # Extract group ID from URL
                    group_id = self._extract_group_id(full_url)
                    if group_id:
                        urls.append(full_url)

            return urls

        except Exception as e:
            self.logger.error(f"Error extracting group URLs: {str(e)}")
            return []

    async def _filter_groups(self, context: BrowserContext, group_urls: List[str]) -> List[str]:
        """
        Filter groups based on criteria (member count, group type, etc.)

        Args:
            context: Browser context
            group_urls: List of group URLs to filter

        Returns:
            Filtered list of group URLs
        """
        filtered_urls = []
        min_members = self.config.get("search.filters.min_members", 5000)

        for i, url in enumerate(group_urls):
            self.logger.debug(f"Filtering group {i+1}/{len(group_urls)}")

            try:
                # Open group page
                page = await context.new_page()
                await page.goto(url, wait_until="networkidle")
                await asyncio.sleep(2)

                # Check if group is accessible
                if await self._is_group_accessible(page):
                    # Extract member count
                    member_count = await self._extract_member_count(page)

                    # Check member count threshold
                    if member_count >= min_members:
                        # Check group type (exclude promotional groups)
                        group_type = await self._get_group_type(page)

                        if not self._should_exclude_group(group_type):
                            filtered_urls.append(url)
                            self.logger.debug(f"Group passed filter: {url} ({member_count} members)")
                        else:
                            self.logger.debug(f"Group excluded by type: {group_type}")
                    else:
                        self.logger.debug(f"Group below member threshold: {member_count} < {min_members}")
                else:
                    self.logger.debug(f"Group not accessible: {url}")

                await page.close()

                # Rate limiting
                if i < len(group_urls) - 1:
                    delay = self.config.get("scraping.rate_limiting.delay_between_groups", 10)
                    await asyncio.sleep(delay)

            except Exception as e:
                self.logger.error(f"Error filtering group {url}: {str(e)}")
                continue

        return filtered_urls

    async def navigate_to_group(self, context: BrowserContext, group_url: str) -> Page:
        """
        Navigate to a specific group

        Args:
            context: Browser context
            group_url: Group URL

        Returns:
            Page object for the group
        """
        page = await context.new_page()
        await page.goto(group_url, wait_until="networkidle")
        await asyncio.sleep(2)  # Wait for page to load

        # Check if we're in the group
        if not await self._is_in_group(page):
            self.logger.warning(f"Not in group page: {group_url}")
            await page.close()
            raise ValueError(f"Failed to navigate to group: {group_url}")

        return page

    async def go_to_discussions(self, page: Page) -> None:
        """
        Navigate to the discussions tab of a group

        Args:
            page: Group page
        """
        try:
            # Look for discussions tab
            discussions_tab = page.locator("//span[text()='Discussion']")

            if await discussions_tab.count() > 0:
                await discussions_tab.click()
                await asyncio.sleep(2)  # Wait for discussions to load
                self.logger.debug("Navigated to discussions tab")
            else:
                self.logger.warning("Discussions tab not found")

        except Exception as e:
            self.logger.error(f"Error navigating to discussions: {str(e)}")

    async def _is_group_accessible(self, page: Page) -> bool:
        """Check if group is accessible"""
        try:
            # Check for access denied messages
            access_denied = page.locator("text=This content isn't available")
            if await access_denied.count() > 0:
                return False

            # Check for private group join prompts
            join_button = page.locator("//div[contains(text(), 'Join Group')]")
            if await join_button.count() > 0:
                # We can see the group but need to join
                return True

            # Check for group name (indicates we're in the group)
            group_name = page.locator("h1")
            return await group_name.count() > 0

        except Exception:
            return False

    async def _extract_member_count(self, page: Page) -> int:
        """Extract member count from group page"""
        try:
            # Look for member count text
            member_text = page.locator("//div[contains(text(), 'members') or contains(text(), 'Members')]")

            if await member_text.count() > 0:
                text = await member_text.first.text_content()
                # Extract numbers from text
                numbers = re.findall(r'[\d,]+', text)
                if numbers:
                    # Remove commas and convert to int
                    return int(numbers[0].replace(',', ''))

            return 0
        except Exception:
            return 0

    async def _get_group_type(self, page: Page) -> str:
        """Get group type (public, private, etc.)"""
        try:
            # Look for privacy indicators
            privacy_indicator = page.locator("//span[contains(text(), 'Public') or contains(text(), 'Private') or contains(text(), 'Closed')]")

            if await privacy_indicator.count() > 0:
                return await privacy_indicator.first.text_content()

            return "Unknown"
        except Exception:
            return "Unknown"

    def _should_exclude_group(self, group_type: str) -> bool:
        """Check if group should be excluded based on type and keywords"""
        exclude_keywords = self.config.get("search.filters.exclude_keywords", [])
        include_keywords = self.config.get("search.filters.include_keywords", [])

        # Check exclude keywords in group type
        for keyword in exclude_keywords:
            if keyword.lower() in group_type.lower():
                return True

        # Check if group has any include keywords
        if include_keywords:
            has_include_keyword = any(
                keyword.lower() in group_type.lower()
                for keyword in include_keywords
            )
            if not has_include_keyword:
                return True

        return False

    async def _is_in_group(self, page: Page) -> bool:
        """Check if we're in a group page"""
        try:
            # Check for group-specific elements
            group_indicators = [
                "//h1",  # Group name
                "//div[contains(text(), 'members')]",  # Member count
                "//span[text()='Discussion']",  # Discussions tab
            ]

            for selector in group_indicators:
                element = page.locator(selector)
                if await element.count() > 0:
                    return True

            return False
        except Exception:
            return False

    def _extract_group_id(self, url: str) -> Optional[str]:
        """Extract group ID from URL"""
        try:
            # Pattern for Facebook group URLs
            patterns = [
                r'/groups/(\d+)/',
                r'/groups/([^/]+)/',
                r'group_id=(\d+)'
            ]

            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    return match.group(1)

            return None
        except Exception:
            return None