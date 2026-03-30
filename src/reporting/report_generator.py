"""
Markdown report generator for Facebook group research
"""

import os
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path

from utils.config import Config
from utils.logger import LogMixin


class ReportGenerator(LogMixin):
    """Generate markdown reports from research data"""

    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.output_dir = Path("data/reports")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def generate_report(self, results: List[Dict[str, Any]]) -> str:
        """
        Generate a markdown report from research results

        Args:
            results: List of group results

        Returns:
            Path to generated report file
        """
        self.logger.info(f"Generating report for {len(results)} groups")

        # Sort results by quality score
        sorted_results = sorted(results, key=lambda x: x.get("quality_score", 0), reverse=True)

        # Generate report content
        report_content = self._create_report_content(sorted_results)

        # Save report
        report_path = self._get_report_path()
        self._save_report(report_path, report_content)

        self.logger.info(f"Report saved to: {report_path}")
        return str(report_path)

    def _create_report_content(self, results: List[Dict[str, Any]]) -> str:
        """
        Create markdown report content

        Args:
            results: Sorted list of group results

        Returns:
            Markdown content
        """
        lines = []

        # Header
        lines.append("# E-commerce Facebook Groups - Research Report")
        lines.append("")
        lines.append(f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
        lines.append("")

        # Summary
        lines.append("## Summary")
        lines.append("")
        lines.append(f"**Total Groups Found:** {len(results)}")
        lines.append("")
        lines.append("### Research Criteria")
        lines.append("- Minimum members: 5,000+")
        lines.append("- Active discussions with real engagement")
        lines.append("- Focus on problem-solving communities")
        lines.append("- Exclude promotional/spam groups")
        lines.append("")

        # Table of Contents
        lines.append("## Table of Contents")
        lines.append("")
        lines.append("1. [Top Groups](#top-groups)")
        lines.append("2. [Detailed Analysis](#detailed-analysis)")
        lines.append("3. [Methodology](#methodology)")
        lines.append("")

        # Top Groups Table
        lines.append("## Top Groups")
        lines.append("")
        lines.append("| Group Name | Activity Level | Common Pain Points | Member Count | Quality Score |")
        lines.append("|------------|----------------|-------------------|--------------|---------------|")

        for result in results[:15]:  # Top 15 groups
            group_name = result.get("group_name", "Unknown")
            group_url = result.get("group_url", "")
            activity_level = result.get("activity_level", "Unknown")
            pain_points = result.get("pain_points", [])
            member_count = result.get("member_count", 0)
            quality_score = result.get("quality_score", 0)

            # Format pain points (limit to 2)
            pain_points_text = ", ".join(pain_points[:2])
            if len(pain_points) > 2:
                pain_points_text += "..."

            # Create clickable group name
            group_link = f"[{group_name}]({group_url})"

            # Format member count with commas
            member_count_fmt = f"{member_count:,}"

            # Format quality score
            quality_fmt = f"{quality_score:.1f}/10"

            lines.append(f"| {group_link} | {activity_level} | {pain_points_text} | {member_count_fmt} | {quality_fmt} |")

        lines.append("")

        # Detailed Analysis
        lines.append("## Detailed Analysis")
        lines.append("")

        for i, result in enumerate(results[:10], 1):  # Top 10 detailed analysis
            lines.append(f"### {i}. {result.get('group_name', 'Unknown Group')}")
            lines.append("")

            # Group info
            lines.append(f"**URL:** {result.get('group_url', 'N/A')}")
            lines.append(f"**Members:** {result.get('member_count', 0):,}")
            lines.append(f"**Activity Level:** {result.get('activity_level', 'Unknown')}")
            lines.append(f"**Quality Score:** {result.get('quality_score', 0):.1f}/10")
            lines.append("")

            # Pain points
            pain_points = result.get("pain_points", [])
            if pain_points:
                lines.append("**Common Pain Points:**")
                lines.append("")
                for point in pain_points[:5]:
                    lines.append(f"- {point}")
                lines.append("")
            else:
                lines.append("**Common Pain Points:** None identified")
                lines.append("")

            # Audit details
            audit_details = result.get("audit_details", {})
            if audit_details:
                lines.append("**Audit Results:**")
                lines.append("")
                lines.append(f"- Engagement: {audit_details.get('engagement_check', {}).get('passed', False)}")
                lines.append(f"- Spam Check: {audit_details.get('spam_check', {}).get('passed', False)}")

                metrics = audit_details.get('metrics', {})
                if metrics:
                    lines.append(f"- Posts Analyzed: {metrics.get('total_posts', 0)}")
                    lines.append(f"- Avg Comments/Post: {metrics.get('avg_comments_per_post', 0):.1f}")
                    lines.append(f"- Spam Ratio: {metrics.get('spam_ratio', 0):.1%}")
                lines.append("")

            lines.append("---")
            lines.append("")

        # Methodology
        lines.append("## Methodology")
        lines.append("")
        lines.append("### Search Keywords")
        lines.append("")
        keywords = self.config.get("search.keywords", [])
        for keyword in keywords:
            lines.append(f"- {keyword}")
        lines.append("")

        lines.append("### Audit Criteria")
        lines.append("")
        lines.append(f"- Minimum posts checked: {self.config.get('audit.posts_to_check', 10)}")
        lines.append(f"- Minimum comments per post: {self.config.get('audit.min_comments_per_post', 5)}")
        lines.append(f"- Minimum unique commenters: {self.config.get('audit.min_unique_commenters', 3)}")
        lines.append(f"- Maximum spam ratio: {self.config.get('audit.spam_threshold', 0.5):.0%}")
        lines.append("")

        lines.append("### Pain Point Keywords")
        lines.append("")
        pain_keywords = self.config.get("audit.pain_point_keywords", [])
        for keyword in pain_keywords[:10]:  # Show first 10
            lines.append(f"- {keyword}")
        if len(pain_keywords) > 10:
            lines.append(f"- ... and {len(pain_keywords) - 10} more")
        lines.append("")

        # Footer
        lines.append("---")
        lines.append("")
        lines.append("*Report generated by Facebook Group Research Automation Tool*")
        lines.append("*For e-commerce service provision and lead generation*")

        return "\n".join(lines)

    def _get_report_path(self) -> Path:
        """
        Get report file path with timestamp

        Returns:
            Path object for report file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = self.config.get("reporting.output_file", "ecommerce_leads.md")

        if default_name == "ecommerce_leads.md":
            # Use timestamped version
            return self.output_dir / f"ecommerce_leads_{timestamp}.md"
        else:
            return Path(default_name)

    def _save_report(self, path: Path, content: str) -> None:
        """
        Save report to file

        Args:
            path: Path to save report
            content: Report content
        """
        try:
            # Ensure directory exists
            path.parent.mkdir(parents=True, exist_ok=True)

            # Write content
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)

            self.logger.debug(f"Report saved to {path}")
        except Exception as e:
            self.logger.error(f"Failed to save report: {str(e)}")
            raise

    def generate_quick_summary(self, results: List[Dict[str, Any]]) -> str:
        """
        Generate a quick summary for console output

        Args:
            results: List of group results

        Returns:
            Summary text
        """
        if not results:
            return "No groups found matching criteria."

        summary = []
        summary.append("QUICK SUMMARY")
        summary.append("=" * 50)

        # Top 5 groups
        top_groups = sorted(results, key=lambda x: x.get("quality_score", 0), reverse=True)[:5]

        for i, group in enumerate(top_groups, 1):
            name = group.get("group_name", "Unknown")
            members = group.get("member_count", 0)
            activity = group.get("activity_level", "Unknown")
            score = group.get("quality_score", 0)

            summary.append(f"{i}. {name}")
            summary.append(f"   Members: {members:,}")
            summary.append(f"   Activity: {activity}")
            summary.append(f"   Score: {score:.1f}/10")

            # Show top pain point
            pain_points = group.get("pain_points", [])
            if pain_points:
                summary.append(f"   Top Issue: {pain_points[0][:50]}...")

            summary.append("")

        summary.append(f"Total groups found: {len(results)}")
        summary.append("=" * 50)

        return "\n".join(summary)