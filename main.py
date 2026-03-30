#!/usr/bin/env python3
"""
Facebook Group Research Automation Tool
Autonomous research and lead generation for e-commerce service provision
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from browser.auth_manager import AuthManager
from browser.navigator import GroupNavigator
from browser.scraper import GroupScraper
from analysis.auditor import GroupAuditor
from reporting.report_generator import ReportGenerator
from utils.config import Config
from utils.logger import setup_logger


class FacebookGroupResearch:
    """Main orchestrator for Facebook group research automation"""

    def __init__(self, config_path="config/settings.yaml"):
        self.config = Config(config_path)
        self.logger = setup_logger(__name__)

        # Initialize components
        self.auth_manager = AuthManager(self.config)
        self.navigator = GroupNavigator(self.config)
        self.scraper = GroupScraper(self.config)
        self.auditor = GroupAuditor(self.config)
        self.reporter = ReportGenerator(self.config)

        self.results = []

    async def run(self):
        """Execute the complete research workflow"""
        self.logger.info("Starting Facebook Group Research Automation")

        try:
            # Phase 1: Authentication
            self.logger.info("Phase 1: Authentication")
            browser_context = await self.auth_manager.authenticate()
            if not browser_context:
                self.logger.error("Authentication failed")
                return False

            # Phase 2: Group Discovery
            self.logger.info("Phase 2: Group Discovery")
            groups = await self.navigator.discover_groups(browser_context)
            self.logger.info(f"Found {len(groups)} potential groups")

            # Phase 3: Group Audit & Data Extraction
            self.logger.info("Phase 3: Group Audit & Data Extraction")
            for i, group_url in enumerate(groups, 1):
                self.logger.info(f"Processing group {i}/{len(groups)}: {group_url}")

                try:
                    # Navigate to group
                    group_page = await self.navigator.navigate_to_group(browser_context, group_url)

                    # Extract basic group info
                    group_info = await self.scraper.extract_group_info(group_page)

                    # Check member count threshold
                    if group_info.get("member_count", 0) < self.config.get("search.filters.min_members", 5000):
                        self.logger.info(f"Skipping group: Below member threshold")
                        continue

                    # Navigate to discussions
                    await self.navigator.go_to_discussions(group_page)

                    # Extract recent posts
                    posts = await self.scraper.extract_recent_posts(
                        group_page,
                        self.config.get("audit.posts_to_check", 10)
                    )

                    # Audit group quality
                    audit_result = self.auditor.audit_group(group_info, posts)

                    if audit_result["passed"]:
                        # Extract pain points
                        pain_points = self.auditor.extract_pain_points(posts)

                        # Calculate activity level
                        activity_level = self.auditor.calculate_activity_level(posts)

                        # Prepare result
                        result = {
                            "group_name": group_info.get("name", "Unknown"),
                            "group_url": group_url,
                            "member_count": group_info.get("member_count", 0),
                            "activity_level": activity_level,
                            "pain_points": pain_points,
                            "quality_score": audit_result.get("quality_score", 0),
                            "audit_details": audit_result
                        }

                        self.results.append(result)
                        self.logger.info(f"Group passed audit: {group_info.get('name')}")
                    else:
                        self.logger.info(f"Group failed audit: {audit_result.get('failure_reason')}")

                    # Close group page
                    await group_page.close()

                    # Rate limiting
                    if i < len(groups):
                        delay = self.config.get("scraping.rate_limiting.delay_between_groups", 10)
                        self.logger.info(f"Waiting {delay} seconds before next group...")
                        await asyncio.sleep(delay)

                except Exception as e:
                    self.logger.error(f"Error processing group {group_url}: {str(e)}")
                    continue

            # Phase 4: Reporting
            self.logger.info("Phase 4: Reporting")
            if self.results:
                report_path = await self.reporter.generate_report(self.results)
                self.logger.info(f"Report generated: {report_path}")

                # Print summary
                self.print_summary()
            else:
                self.logger.warning("No groups passed the audit criteria")

            # Cleanup
            await browser_context.close()

            self.logger.info("Research completed successfully")
            return True

        except Exception as e:
            self.logger.error(f"Research failed: {str(e)}")
            return False

    def print_summary(self):
        """Print a summary of the research results"""
        print("\n" + "="*60)
        print("FACEBOOK GROUP RESEARCH SUMMARY")
        print("="*60)
        print(f"Total groups processed: {len(self.results)}")

        if self.results:
            print("\nTop Groups Found:")
            print("-"*60)

            # Sort by quality score
            sorted_results = sorted(self.results, key=lambda x: x["quality_score"], reverse=True)

            for i, result in enumerate(sorted_results[:5], 1):
                print(f"{i}. {result['group_name']}")
                print(f"   URL: {result['group_url']}")
                print(f"   Members: {result['member_count']:,}")
                print(f"   Activity: {result['activity_level']}")
                print(f"   Quality Score: {result['quality_score']:.1f}/10")

                if result['pain_points']:
                    print(f"   Top Pain Points: {', '.join(result['pain_points'][:3])}")
                print()

        print(f"Report saved to: {self.config.get('reporting.output_file', 'data/reports/ecommerce_leads.md')}")
        print("="*60)


async def main():
    """Main entry point"""
    research = FacebookGroupResearch()
    success = await research.run()

    if not success:
        print("\nResearch failed. Check logs for details.")
        sys.exit(1)


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())