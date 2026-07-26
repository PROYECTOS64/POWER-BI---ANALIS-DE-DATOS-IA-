import pandas as pd
import pytest
from pbi_copiloto.generators.rfm_engine import RFMEngine

def test_rfm_engine():
    settings = {}
    engine = RFMEngine(settings)
    
    # Create dummy DataFrame with duplicated recency
    data = {
        'id_cliente': list(range(10)),
        'fecha_compra': ['2023-01-01']*5 + ['2023-12-01']*5,
        'monto': [100, 500, 50, 10, 20, 100, 500, 50, 10, 20]
    }
    df = pd.DataFrame(data)
    
    rfm_df = engine.calculate_rfm_from_dataframe(df, 'id_cliente', 'fecha_compra', 'monto')
    
    assert not rfm_df.empty
    assert 'segmento' in rfm_df.columns
    
    dax_dict = engine.generate_rfm_dax("")
    assert 'segmentos_rfm_dax' in dax_dict
    assert 'segmento_premium_dax' in dax_dict
    assert 'r_score_dax' in dax_dict
    assert 'f_score_dax' in dax_dict
    assert 'm_score_dax' in dax_dict
