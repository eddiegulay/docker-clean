"""Setup configuration for Docker Hub Cleanup Tool."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="dockerhub-cleanup",
    version="1.0.0",
    author="Eddie Gulay",
    author_email="",
    description="Automatically clean up old Docker images from Docker Hub repositories",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/eddiegulay/docker-clean",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Build Tools",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "requests>=2.31.0",
        "pydantic>=2.0.0",
        "pydantic-settings>=2.0.0",
        "python-dotenv>=1.0.0",
        "colorlog>=6.7.0",
    ],
    entry_points={
        "console_scripts": [
            "dockerhub-cleanup=dockerhub_cleanup.cli:main",
        ],
    },
)
