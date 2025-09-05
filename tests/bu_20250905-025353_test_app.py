import pytest
from app import main
def test_main(): assert main("world") == "Hello, world!"

