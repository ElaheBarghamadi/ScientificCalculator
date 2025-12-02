from setuptools import setup, find_packages

setup(
    name="scientific-calculator",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "PyQt5>=5.15.0",
    ],
    entry_points={
        "console_scripts": [
            "scientific-calculator=main:main",
        ],
    },
)
