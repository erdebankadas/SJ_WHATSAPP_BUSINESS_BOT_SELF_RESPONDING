"""
Simple in-memory key-value store.
Data is lost on restart (as per spec: products reload from Excel on restart).
"""

# Global in-memory store
db = {}
