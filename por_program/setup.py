from setuptools import setup, find_packages

setup(
    name="por_program",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="Multi-function well log interpretation program (porosity-based)",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/por_program",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "pandas>=1.3.0",
        "numpy>=1.21.0",
        "matplotlib>=3.4.0",
        "scipy>=1.7.0",
        "scikit-learn>=1.0.0",
        "lasio>=0.31",
        "python-docx>=0.8.11",
        "pyyaml>=5.4.0",
    ],
    entry_points={
        "console_scripts": [
            "por=cli:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.7",
)