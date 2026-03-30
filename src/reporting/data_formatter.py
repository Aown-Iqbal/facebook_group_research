"""
Data formatting and validation utilities
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional
from pathlib import Path

from utils.logger import LogMixin


class DataFormatter(LogMixin):
    """Format and validate research data"""

    def __init__(self):
        super().__init__()

    def format_group_data(self, group_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format group data for consistency

        Args:
            group_data: Raw group data

        Returns:
            Formatted group data
        """
        formatted = group_data.copy()

        # Ensure required fields
        formatted.setdefault("group_name", "Unknown")
        formatted.setdefault("group_url", "")
        formatted.setdefault("member_count", 0)
        formatted.setdefault("activity_level", "Unknown")
        formatted.setdefault("pain_points", [])
        formatted.setdefault("quality_score", 0.0)
        formatted.setdefault("scraped_at", datetime.now().isoformat())

        # Clean up strings
        if isinstance(formatted["group_name"], str):
            formatted["group_name"] = formatted["group_name"].strip()

        if isinstance(formatted["activity_level"], str):
            formatted["activity_level"] = formatted["activity_level"].strip()

        # Format pain points
        if isinstance(formatted["pain_points"], list):
            formatted["pain_points"] = [
                str(point).strip()[:200]  # Limit length
                for point in formatted["pain_points"]
                if point and str(point).strip()
            ]

        # Ensure quality score is float
        try:
            formatted["quality_score"] = float(formatted["quality_score"])
        except (ValueError, TypeError):
            formatted["quality_score"] = 0.0

        # Ensure member count is int
        try:
            formatted["member_count"] = int(formatted["member_count"])
        except (ValueError, TypeError):
            formatted["member_count"] = 0

        return formatted

    def validate_group_data(self, group_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate group data and return validation results

        Args:
            group_data: Group data to validate

        Returns:
            Validation results dictionary
        """
        validation = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }

        # Check required fields
        required_fields = ["group_name", "group_url", "member_count"]
        for field in required_fields:
            if field not in group_data or not group_data[field]:
                validation["is_valid"] = False
                validation["errors"].append(f"Missing required field: {field}")

        # Validate URL format
        url = group_data.get("group_url", "")
        if url and not self._is_valid_url(url):
            validation["warnings"].append(f"Invalid URL format: {url}")

        # Validate member count
        member_count = group_data.get("member_count", 0)
        if not isinstance(member_count, (int, float)) or member_count < 0:
            validation["warnings"].append(f"Invalid member count: {member_count}")

        # Validate quality score
        quality_score = group_data.get("quality_score", 0)
        if not isinstance(quality_score, (int, float)) or quality_score < 0 or quality_score > 10:
            validation["warnings"].append(f"Invalid quality score: {quality_score}")

        # Validate pain points
        pain_points = group_data.get("pain_points", [])
        if not isinstance(pain_points, list):
            validation["warnings"].append("Pain points should be a list")
        else:
            for i, point in enumerate(pain_points):
                if not isinstance(point, str):
                    validation["warnings"].append(f"Pain point {i} is not a string")

        return validation

    def _is_valid_url(self, url: str) -> bool:
        """
        Basic URL validation

        Args:
            url: URL to validate

        Returns:
            True if URL appears valid
        """
        if not url:
            return False

        # Basic checks
        if not url.startswith(("http://", "https://")):
            return False

        if "facebook.com" not in url and "fb.com" not in url:
            return False

        return True

    def format_for_export(self, results: List[Dict[str, Any]], format_type: str = "json") -> str:
        """
        Format results for export in different formats

        Args:
            results: List of group results
            format_type: Export format (json, csv, markdown)

        Returns:
            Formatted string
        """
        if format_type.lower() == "json":
            return self._format_as_json(results)
        elif format_type.lower() == "csv":
            return self._format_as_csv(results)
        elif format_type.lower() == "markdown":
            return self._format_as_markdown(results)
        else:
            raise ValueError(f"Unsupported format: {format_type}")

    def _format_as_json(self, results: List[Dict[str, Any]]) -> str:
        """Format results as JSON"""
        export_data = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "total_groups": len(results),
                "version": "1.0"
            },
            "groups": results
        }

        return json.dumps(export_data, indent=2, ensure_ascii=False)

    def _format_as_csv(self, results: List[Dict[str, Any]]) -> str:
        """Format results as CSV"""
        if not results:
            return ""

        # Get all possible field names
        field_names = set()
        for result in results:
            field_names.update(result.keys())

        # Define column order
        columns = [
            "group_name", "group_url", "member_count", "activity_level",
            "quality_score", "pain_points"
        ]

        # Add any extra fields
        extra_fields = sorted(field_names - set(columns))
        columns.extend(extra_fields)

        # Build CSV
        lines = []
        lines.append(",".join(columns))

        for result in results:
            row = []
            for column in columns:
                value = result.get(column, "")

                # Format special fields
                if column == "pain_points" and isinstance(value, list):
                    value = "; ".join(value)
                elif isinstance(value, (list, dict)):
                    value = str(value)

                # Escape commas and quotes
                if isinstance(value, str):
                    value = value.replace('"', '""')
                    if ',' in value or '"' in value:
                        value = f'"{value}"'

                row.append(str(value))

            lines.append(",".join(row))

        return "\n".join(lines)

    def _format_as_markdown(self, results: List[Dict[str, Any]]) -> str:
        """Format results as markdown table"""
        if not results:
            return "No results"

        lines = []
        lines.append("| Group Name | Members | Activity | Quality | Top Pain Point |")
        lines.append("|------------|---------|----------|---------|----------------|")

        for result in results:
            name = result.get("group_name", "Unknown")
            url = result.get("group_url", "")
            members = result.get("member_count", 0)
            activity = result.get("activity_level", "Unknown")
            quality = result.get("quality_score", 0)
            pain_points = result.get("pain_points", [])

            # Create clickable name
            name_display = f"[{name}]({url})" if url else name

            # Format members with commas
            members_display = f"{members:,}"

            # Format quality score
            quality_display = f"{quality:.1f}/10"

            # Get top pain point
            top_pain = pain_points[0][:50] + "..." if pain_points else "None"

            lines.append(f"| {name_display} | {members_display} | {activity} | {quality_display} | {top_pain} |")

        return "\n".join(lines)

    def save_to_file(self, data: Any, file_path: Path, format_type: str = "json") -> bool:
        """
        Save data to file in specified format

        Args:
            data: Data to save
            file_path: Path to save file
            format_type: Format to save as

        Returns:
            True if successful, False otherwise
        """
        try:
            # Ensure directory exists
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # Format data
            if format_type.lower() == "json":
                if isinstance(data, (dict, list)):
                    content = json.dumps(data, indent=2, ensure_ascii=False)
                else:
                    content = str(data)
            elif format_type.lower() == "txt":
                content = str(data)
            else:
                self.logger.error(f"Unsupported format for file save: {format_type}")
                return False

            # Write to file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

            self.logger.debug(f"Data saved to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to save data to file: {str(e)}")
            return False