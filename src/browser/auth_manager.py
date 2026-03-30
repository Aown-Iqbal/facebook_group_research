"""
Facebook authentication manager using Playwright
"""

import asyncio
import json
from pathlib import Path
from typing import Optional, Dict, Any
from playwright.async_api import async_playwright, BrowserContext, Page

from utils.config import Config
from utils.logger import LogMixin


class AuthManager(LogMixin):
    """Manage Facebook authentication and session persistence"""

    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.session_dir = Path("sessions")
        self.session_dir.mkdir(exist_ok=True)
        self.session_file = self.session_dir / "facebook_session.json"

    async def authenticate(self) -> Optional[BrowserContext]:
        """
        Authenticate with Facebook and return browser context

        Returns:
            Authenticated browser context or None if authentication fails
        """
        self.logger.info("Starting Facebook authentication")

        try:
            # Try to load existing session
            context = await self._load_existing_session()
            if context:
                self.logger.info("Loaded existing session")
                return context

            # Create new session
            self.logger.info("No existing session found, creating new authentication")
            context = await self._create_new_session()

            if context:
                # Save session for future use
                await self._save_session(context)
                self.logger.info("Authentication successful")
            else:
                self.logger.error("Authentication failed")

            return context

        except Exception as e:
            self.logger.error(f"Authentication error: {str(e)}")
            return None

    async def _load_existing_session(self) -> Optional[BrowserContext]:
        """
        Load existing session from file

        Returns:
            Browser context if session is valid, None otherwise
        """
        if not self.session_file.exists():
            return None

        try:
            with open(self.session_file, 'r') as f:
                session_data = json.load(f)

            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=self.config.get("facebook.browser.headless", False),
                    slow_mo=self.config.get("facebook.browser.slow_mo", 100)
                )

                context = await browser.new_context(
                    viewport=self.config.get("facebook.browser.viewport"),
                    user_agent=self.config.get("facebook.browser.user_agent"),
                    storage_state=session_data
                )

                # Test if session is still valid
                page = await context.new_page()
                await page.goto(self.config.get("facebook.base_url"), wait_until="networkidle")

                # Check if we're logged in
                if await self._is_logged_in(page):
                    self.logger.debug("Existing session is valid")
                    await page.close()
                    return context
                else:
                    self.logger.debug("Existing session expired")
                    await context.close()
                    return None

        except Exception as e:
            self.logger.warning(f"Failed to load session: {str(e)}")
            return None

    async def _create_new_session(self) -> Optional[BrowserContext]:
        """
        Create new Facebook session with manual login

        Returns:
            Authenticated browser context or None
        """
        self.logger.info("Please log in to Facebook in the browser window")

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=False,  # Always show browser for manual login
                slow_mo=self.config.get("facebook.browser.slow_mo", 100)
            )

            context = await browser.new_context(
                viewport=self.config.get("facebook.browser.viewport"),
                user_agent=self.config.get("facebook.browser.user_agent")
            )

            page = await context.new_page()
            await page.goto(self.config.get("facebook.login_url"), wait_until="networkidle")

            # Wait for manual login
            self.logger.info("Waiting for manual login...")
            self.logger.info("Please log in to Facebook in the opened browser window")

            # Poll for successful login
            max_wait_time = 300  # 5 minutes
            wait_interval = 5
            elapsed = 0

            while elapsed < max_wait_time:
                if await self._is_logged_in(page):
                    self.logger.info("Login detected")
                    await page.close()
                    return context

                self.logger.debug(f"Waiting for login... ({elapsed}/{max_wait_time}s)")
                await asyncio.sleep(wait_interval)
                elapsed += wait_interval

            self.logger.error("Login timeout - no login detected")
            await context.close()
            return None

    async def _is_logged_in(self, page: Page) -> bool:
        """
        Check if user is logged in to Facebook

        Args:
            page: Playwright page object

        Returns:
            True if logged in, False otherwise
        """
        try:
            # Check for login indicators
            login_indicators = [
                "//a[contains(@href, '/logout')]",
                "//div[contains(@aria-label, 'Your profile')]",
                "//span[text()='Facebook']/following::span[text()='Home']"
            ]

            for selector in login_indicators:
                element = page.locator(selector)
                if await element.count() > 0:
                    return True

            # Check for login page indicators
            login_page_indicators = [
                "//input[@name='email']",
                "//input[@name='pass']",
                "//button[contains(@name, 'login')]"
            ]

            for selector in login_page_indicators:
                element = page.locator(selector)
                if await element.count() > 0:
                    return False

            # Default to not logged in if unsure
            return False

        except Exception:
            return False

    async def _save_session(self, context: BrowserContext) -> bool:
        """
        Save browser session state to file

        Args:
            context: Browser context to save

        Returns:
            True if successful, False otherwise
        """
        try:
            storage_state = await context.storage_state()
            with open(self.session_file, 'w') as f:
                json.dump(storage_state, f)
            self.logger.debug(f"Session saved to {self.session_file}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to save session: {str(e)}")
            return False

    async def clear_session(self) -> bool:
        """
        Clear saved session

        Returns:
            True if successful, False otherwise
        """
        try:
            if self.session_file.exists():
                self.session_file.unlink()
                self.logger.info("Session cleared")
            return True
        except Exception as e:
            self.logger.error(f"Failed to clear session: {str(e)}")
            return False

    async def validate_session(self, context: BrowserContext) -> bool:
        """
        Validate that session is still active

        Args:
            context: Browser context to validate

        Returns:
            True if session is valid, False otherwise
        """
        try:
            page = await context.new_page()
            await page.goto(self.config.get("facebook.base_url"), wait_until="networkidle")

            is_logged_in = await self._is_logged_in(page)
            await page.close()

            return is_logged_in
        except Exception as e:
            self.logger.error(f"Session validation error: {str(e)}")
            return False