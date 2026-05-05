"""Setup script for temple cases pipeline."""

from setuptools import find_packages, setup

setup(
    name="temple-cases-pipeline",
    version="0.1.0",
    description="Production-grade document processing pipeline for Kerala temple court cases",
    author="Temple Cases Team",
    python_requires=">=3.11",
    packages=find_packages(exclude=["tests", "tests.*"]),
    install_requires=[
        "python-docx==1.1.0",
        "mammoth==1.6.0",
        "pydantic==2.6.1",
        "pydantic-settings==2.1.0",
        "PyYAML==6.0.1",
        "python-dotenv==1.0.1",
        "pandas==2.2.0",
        "openpyxl==3.1.2",
        "gspread==6.0.2",
        "google-auth==2.27.0",
        "sqlalchemy==2.0.25",
        "structlog==24.1.0",
        "colorama==0.4.6",
        "python-dateutil==2.8.2",
    ],
    extras_require={
        "dev": [
            "pytest==8.0.0",
            "pytest-cov==4.1.0",
            "pytest-mock==3.12.0",
            "black==24.1.1",
            "ruff==0.2.1",
            "mypy==1.8.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "temple-pipeline=temple_cases_pipeline.main:main",
        ],
    },
)
