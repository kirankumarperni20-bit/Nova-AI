import sys
import os

# Set 'src' folder on top of import paths automatically
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "src")))

from main import main

if __name__ == "__main__":
    main()
