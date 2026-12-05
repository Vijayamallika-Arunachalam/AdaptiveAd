
from sklearn.base import BaseEstimator, TransformerMixin


class NumberFeatures(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return [[float(row[0]), float(row[5])] for row in X]


class CategoryFeatures(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return [
            [row[1], row[2], row[3], row[4]]
            for row in X
        ]


class TextFeatures(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return [row[6] for row in X]
