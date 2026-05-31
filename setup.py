from setuptools import setup, find_packages

setup(
    name="git-heatmap",
    version="1.0.0",
    description="Generate beautiful GitHub-style contribution heatmaps from any Git repo",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="IndraTensei",
    author_email="",
    url="https://github.com/IndraTensei/git-heatmap",
    py_modules=["git_heatmap"],
    python_requires=">=3.7",
    entry_points={
        "console_scripts": [
            "git-heatmap=git_heatmap:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Topic :: Software Development :: Version Control",
        "Topic :: Utilities",
    ],
    keywords="git heatmap contribution visualization terminal cli",
)
