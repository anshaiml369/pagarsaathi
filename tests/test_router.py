"""router.classify: wage, legal or offtopic for a worker's first line. Conservative: unsure means wage."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import router  # noqa: E402

WAGE = [
    "thekedar ne paise nahi diye",
    "maine 6 din kaam kiya, 700 roz, advance nahi, kuch nahi mila",
    "malik ne do hafte ki pagar nahi di",
    "my contractor did not pay me for 10 days",
    "overtime ka double milta hai kya",
    "ठेकेदार ने पैसे नहीं दिए",
    "मी 5 दिवस काम केलं, पैसे मिळाले नाहीत",           # Marathi
    "શેઠે મને પગાર નથી આપ્યો",                          # Gujarati
    "advance kata ke paise baaki hain",
    "mahine ki salary 8000 thi, aadhi mili",
]
LEGAL = [
    "main ek mahine medical leave par rahunga, kya naukri ja sakti hai?",
    "emergency fund chahiye, advance mil sakta hai?",
    "minimum wage in Maharashtra",
    "what are my rights as a worker?",
    "kya beemar hone par chhutti milti hai?",
    "PF ka kya niyam hai?",
    "मेडिकल छुट्टी में क्या नौकरी जा सकती है?",
    "किमान वेतन किती आहे?",                               # Marathi
    "કાયદો શું કહે છે?",                                 # Gujarati
    "what does the law say about sick leave?",
]
OFFTOPIC = [
    "2+2",
    "12 * 3",
    "who built you",
    "aaj mausam kaisa hai",
    "tell me a joke",
    "what is 15 / 3",
    "are you a government app?",
    "cricket score kya hai?",
    "aaj mausam kaisa hai bhai?",
    "kaun ho tum?",
]


@pytest.mark.parametrize("text", WAGE)
def test_wage(text):
    assert router.classify(text) == "wage"


@pytest.mark.parametrize("text", LEGAL)
def test_legal(text):
    assert router.classify(text) == "legal"


@pytest.mark.parametrize("text", OFFTOPIC)
def test_offtopic(text):
    assert router.classify(text) == "offtopic"


def test_three_labels_and_thirty_cases():
    assert len(WAGE) == len(LEGAL) == len(OFFTOPIC) == 10
    assert {router.classify(t) for t in WAGE + LEGAL + OFFTOPIC} == {"wage", "legal", "offtopic"}
