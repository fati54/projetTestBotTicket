import pytest
from app import main
def test_main(): assert main("world") == "Hello, world!"
def test_main_error():
    with pytest.raises(ValueError):
        # ce test échouera tant que l'app ne lève pas l'erreur;
        # on le laisse pour vérifier que l'agent saura l'ajouter.
        main("error")
