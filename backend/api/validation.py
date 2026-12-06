"""Validate the entire CSV in bounded chunks before storing dataset metadata."""
import csv
import numpy as np
import pandas as pd


def validate_retail_csv(path):
    required = {'InvoiceNo', 'Quantity', 'UnitPrice', 'InvoiceDate'}
    with open(path, newline='', encoding='latin1') as source:
        reader = csv.reader(source, strict=True)
        try:
            header = next(reader)
            if len(set(header)) != len(header) or not required.issubset(header):
                raise ValueError('Missing or duplicate columns.')
            for row in reader:
                if row and len(row) != len(header):
                    raise ValueError('Inconsistent row width.')
        except (StopIteration, csv.Error) as exc:
            raise ValueError('Invalid CSV.') from exc
    rows = 0
    has_sale = False
    for chunk in pd.read_csv(path, encoding='latin1', chunksize=10000):
        for column in ['Quantity', 'UnitPrice']:
            values = pd.to_numeric(chunk[column], errors='coerce')
            if not np.isfinite(values).all():
                raise ValueError('Invalid numeric value.')
            chunk[column] = values
        if chunk['InvoiceNo'].isna().any() or chunk['InvoiceNo'].astype(str).str.strip().eq('').any():
            raise ValueError('Missing invoice number.')
        if pd.to_datetime(chunk['InvoiceDate'], errors='coerce', format='mixed').isna().any():
            raise ValueError('Invalid invoice date.')
        has_sale |= bool(((chunk['Quantity'] > 0) & (chunk['UnitPrice'] > 0)).any())
        rows += len(chunk)
    if not rows or not has_sale:
        raise ValueError('No positive sales.')
    return rows, len(header)
