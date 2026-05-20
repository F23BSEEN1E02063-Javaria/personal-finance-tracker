import pandas as pd
from sklearn.feature_extraction.text import \
    TfidfVectorizer  # Text ko numerical matrices mein transform karne ke liye module
from sklearn.naive_bayes import MultinomialNB  # Text Classification machine learning algorithm model
from tracker.models import Transaction


def train_and_predict_category(user, transaction_description):
    """
    User ki pichli categorized descriptions ke data par ML model
    on-the-fly train karta hai aur category predict karta hai.
    """
    # Step 1: User ke database se pichli transactions fetch karein jin me categories link hain
    past_txs = Transaction.objects.filter(user=user, category__isnull=False).values('description', 'category_id')

    # Validation step: Training parameters criteria check minimum samples (kam se kam 5 records zaroori hain)
    if len(past_txs) < 5:
        return fallback_rule_classifier(
            transaction_description)  # Training data kam hai to standard matching trigger ho

    # Step 2: QuerySet ko Python Pandas Dataframe mein load karein clean execution ke liye
    df = pd.DataFrame(past_txs)
    df['description'] = df['description'].fillna('').str.lower()  # Strip text elements into lowercase format

    # Step 3: Text elements vector model generation mathematically (ngram boundaries extracted)
    vectorizer = TfidfVectorizer(ngram_range=(1, 2))
    X = vectorizer.fit_transform(df['description'])  # Features calculation vector matrix generate ho gayi
    y = df['category_id']  # Label output target

    # Step 4: Model instance build & training process
    clf = MultinomialNB()
    clf.fit(X, y)  # Algorithm training sequence completed

    # Step 5: Predicted output for incoming transaction description parameter
    test_vector = vectorizer.transform([transaction_description.lower()])
    predicted_category_id = clf.predict(test_vector)[0]  # Predict output index array value

    return int(predicted_category_id)  # Return predicted database index value of Category


def fallback_rule_classifier(description):
    """
    Manual rule system: Agar user ke database mein training data na ho,
    to ye basic keywords scanning mapping check karega.
    """
    desc = description.lower()

    # Custom keywords predefined mappings list
    keywords = {
        'salary': 'Salary', 'income': 'Salary', 'bonus': 'Bonus',
        'food': 'Food', 'restaurant': 'Food', 'kfc': 'Food', 'mcdonald': 'Food',
        'uber': 'Travel', 'indrive': 'Travel', 'fuel': 'Travel', 'petrol': 'Travel',
        'netflix': 'Entertainment', 'spotify': 'Entertainment',
        'bill': 'Utilities', 'electricity': 'Utilities', 'internet': 'Utilities'
    }

    for word, target_category in keywords.items():
        if word in desc:
            return target_category  # Match keyword string return

    return "Miscellaneous"  # Default backup category classification string
