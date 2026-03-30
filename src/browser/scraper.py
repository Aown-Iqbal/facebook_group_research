"""
Facebook group data scraper
"""

import asyncio
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from playwright.async_api import Page, Locator

from utils.config import Config
from utils.logger import LogMixin


class GroupScraper(LogMixin):
    """Scrape data from Facebook groups"""

    def __init__(self, config: Config):
        super().__init__()
        self.config = config

    async def extract_group_info(self, page: Page) -> Dict[str, Any]:
        """
        Extract basic information from group page

        Args:
            page: Group page

        Returns:
            Dictionary with group information
        """
        self.logger.debug("Extracting group information")

        group_info = {
            "name": "",
            "member_count": 0,
            "description": "",
            "privacy": "",
            "url": page.url,
            "scraped_at": datetime.now().isoformat()
        }

        try:
            # Extract group name
            group_name = await self._extract_group_name(page)
            group_info["name"] = group_name

            # Extract member count
            member_count = await self._extract_member_count(page)
            group_info["member_count"] = member_count

            # Extract group description
            description = await self._extract_description(page)
            group_info["description"] = description

            # Extract privacy setting
            privacy = await self._extract_privacy(page)
            group_info["privacy"] = privacy

            self.logger.debug(f"Group info extracted: {group_name} ({member_count} members)")
            return group_info

        except Exception as e:
            self.logger.error(f"Error extracting group info: {str(e)}")
            return group_info

    async def extract_recent_posts(self, page: Page, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Extract recent posts from group discussions

        Args:
            page: Group discussions page
            limit: Maximum number of posts to extract

        Returns:
            List of post dictionaries
        """
        self.logger.debug(f"Extracting {limit} recent posts")

        posts = []
        try:
            # Scroll to load more posts
            await self._scroll_for_posts(page)

            # Find post elements
            post_elements = page.locator("div[role='article']")
            post_count = await post_elements.count()

            self.logger.debug(f"Found {post_count} post elements")

            # Extract data from each post
            for i in range(min(post_count, limit)):
                try:
                    post_element = post_elements.nth(i)
                    post_data = await self._extract_post_data(post_element)

                    if post_data:
                        posts.append(post_data)

                    # Rate limiting between posts
                    if i < min(post_count, limit) - 1:
                        delay = self.config.get("scraping.rate_limiting.delay_between_actions", 2)
                        await asyncio.sleep(delay)

                except Exception as e:
                    self.logger.error(f"Error extracting post {i}: {str(e)}")
                    continue

            self.logger.debug(f"Successfully extracted {len(posts)} posts")
            return posts

        except Exception as e:
            self.logger.error(f"Error extracting posts: {str(e)}")
            return posts

    async def _extract_group_name(self, page: Page) -> str:
        """Extract group name"""
        try:
            # Look for group name in h1
            name_element = page.locator("h1").first
            if await name_element.count() > 0:
                return await name_element.text_content() or ""

            # Alternative selectors
            selectors = [
                "//div[@role='main']//h1",
                "//span[@dir='auto']//span",
                "//div[contains(@class, 'group-name')]"
            ]

            for selector in selectors:
                element = page.locator(selector).first
                if await element.count() > 0:
                    text = await element.text_content()
                    if text:
                        return text.strip()

            return ""
        except Exception:
            return ""

    async def _extract_member_count(self, page: Page) -> int:
        """Extract member count"""
        try:
            # Look for member count text
            selectors = [
                "//div[contains(text(), 'members')]",
                "//div[contains(text(), 'Members')]",
                "//span[contains(text(), 'members')]"
            ]

            for selector in selectors:
                element = page.locator(selector)
                if await element.count() > 0:
                    text = await element.first.text_content()
                    # Extract numbers
                    numbers = re.findall(r'[\d,]+', text)
                    if numbers:
                        return int(numbers[0].replace(',', ''))

            return 0
        except Exception:
            return 0

    async def _extract_description(self, page: Page) -> str:
        """Extract group description"""
        try:
            # Look for description
            selectors = [
                "//div[contains(@class, 'group-description')]",
                "//div[contains(text(), 'About')]/following-sibling::div",
                "//div[@data-ad-preview='message']"
            ]

            for selector in selectors:
                element = page.locator(selector)
                if await element.count() > 0:
                    text = await element.first.text_content()
                    if text:
                        return text.strip()[:500]  # Limit length

            return ""
        except Exception:
            return ""

    async def _extract_privacy(self, page: Page) -> str:
        """Extract group privacy setting"""
        try:
            selectors = [
                "//span[contains(text(), 'Public')]",
                "//span[contains(text(), 'Private')]",
                "//span[contains(text(), 'Closed')]"
            ]

            for selector in selectors:
                element = page.locator(selector)
                if await element.count() > 0:
                    return await element.first.text_content()

            return "Unknown"
        except Exception:
            return "Unknown"

    async def _scroll_for_posts(self, page: Page) -> None:
        """Scroll to load more posts"""
        try:
            # Scroll multiple times to load content
            for _ in range(3):
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(2)
        except Exception as e:
            self.logger.warning(f"Error scrolling: {str(e)}")

    async def _extract_post_data(self, post_element: Locator) -> Optional[Dict[str, Any]]:
        """
        Extract data from a single post

        Args:
            post_element: Locator for the post element

        Returns:
            Post data dictionary or None if extraction fails
        """
        try:
            post_data = {
                "content": "",
                "author": "",
                "timestamp": "",
                "comment_count": 0,
                "reaction_count": 0,
                "share_count": 0,
                "has_media": False,
                "url": ""
            }

            # Extract post content
            content = await self._extract_post_content(post_element)
            post_data["content"] = content

            # Extract author
            author = await self._extract_post_author(post_element)
            post_data["author"] = author

            # Extract timestamp
            timestamp = await self._extract_post_timestamp(post_element)
            post_data["timestamp"] = timestamp

            # Extract engagement metrics
            comment_count = await self._extract_comment_count(post_element)
            post_data["comment_count"] = comment_count

            reaction_count = await self._extract_reaction_count(post_element)
            post_data["reaction_count"] = reaction_count

            share_count = await self._extract_share_count(post_element)
            post_data["share_count"] = share_count

            # Check for media
            has_media = await self._check_for_media(post_element)
            post_data["has_media"] = has_media

            # Extract post URL if available
            url = await self._extract_post_url(post_element)
            post_data["url"] = url

            return post_data

        except Exception as e:
            self.logger.debug(f"Error extracting post data: {str(e)}")
            return None

    async def _extract_post_content(self, post_element: Locator) -> str:
        """Extract post text content"""
        try:
            content_element = post_element.locator("div[data-ad-preview='message']")
            if await content_element.count() > 0:
                text = await content_element.text_content()
                return text.strip() if text else ""

            # Alternative selectors
            selectors = [
                "div[dir='auto']",
                "span[dir='auto']",
                "div.userContent"
            ]

            for selector in selectors:
                element = post_element.locator(selector)
                if await element.count() > 0:
                    text = await element.text_content()
                    if text:
                        return text.strip()

            return ""
        except Exception:
            return ""

    async def _extract_post_author(self, post_element: Locator) -> str:
        """Extract post author name"""
        try:
            author_element = post_element.locator("a[role='link'][tabindex='0']").first
            if await author_element.count() > 0:
                return await author_element.text_content() or ""

            return ""
        except Exception:
            return ""

    async def _extract_post_timestamp(self, post_element: Locator) -> str:
        """Extract post timestamp"""
        try:
            time_element = post_element.locator("a[href*='permalink']")
            if await time_element.count() > 0:
                text = await time_element.text_content()
                if text:
                    return text.strip()

            # Look for time abbreviations
            time_patterns = [
                "//span[contains(text(), 'hr')]",
                "//span[contains(text(), 'min')]",
                "//span[contains(text(), 'day')]",
                "//span[contains(text(), 'week')]"
            ]

            for pattern in time_patterns:
                element = post_element.locator(pattern)
                if await element.count() > 0:
                    text = await element.text_content()
                    if text:
                        return text.strip()

            return ""
        except Exception:
            return ""

    async def _extract_comment_count(self, post_element: Locator) -> int:
        """Extract number of comments"""
        try:
            comment_element = post_element.locator("//span[contains(text(), 'comment')]")
            if await comment_element.count() > 0:
                text = await comment_element.text_content()
                numbers = re.findall(r'\d+', text)
                if numbers:
                    return int(numbers[0])

            return 0
        except Exception:
            return 0

    async def _extract_reaction_count(self, post_element: Locator) -> int:
        """Extract number of reactions"""
        try:
            reaction_element = post_element.locator("//span[contains(@aria-label, 'reactions')]")
            if await reaction_element.count() > 0:
                text = await reaction_element.text_content()
                numbers = re.findall(r'\d+', text)
                if numbers:
                    return int(numbers[0])

            return 0
        except Exception:
            return 0

    async def _extract_share_count(self, post_element: Locator) -> int:
        """Extract number of shares"""
        try:
            share_element = post_element.locator("//span[contains(text(), 'share')]")
            if await share_element.count() > 0:
                text = await share_element.text_content()
                numbers = re.findall(r'\d+', text)
                if numbers:
                    return int(numbers[0])

            return 0
        except Exception:
            return 0

    async def _check_for_media(self, post_element: Locator) -> bool:
        """Check if post contains media"""
        try:
            media_selectors = [
                "img",
                "video",
                "div[data-testid='post-media']",
                "div[role='img']"
            ]

            for selector in media_selectors:
                element = post_element.locator(selector)
                if await element.count() > 0:
                    return True

            return False
        except Exception:
            return False

    async def _extract_post_url(self, post_element: Locator) -> str:
        """Extract post URL"""
        try:
            link_element = post_element.locator("a[href*='permalink']")
            if await link_element.count() > 0:
                href = await link_element.get_attribute("href")
                if href:
                    return f"https://www.facebook.com{href}"

            return ""
        except Exception:
            return ""