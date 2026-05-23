from setuptools import setup, find_packages

setup(
    name="event-reporting-friction-analyzer",
    version="0.1.0",
    description="不良事件上报摩擦系数分析器",
    author="Hospital IT Team",
    python_requires=">=3.9",
    packages=find_packages(),
    install_requires=[
        "pandas>=2.0.0",
        "numpy>=1.24.0",
        "scikit-learn>=1.3.0",
        "pyyaml>=6.0",
    ],
    extras_require={
        "dev": [
            "black>=23.0.0",
            "mypy>=1.5.0",
            "pytest>=7.4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "friction-analyzer=src.main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["data/*.csv"],
    },
)