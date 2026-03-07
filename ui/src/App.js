import React, { useState } from 'react';
import './App.css';
import { verifyProduct } from './api';

function App() {
  const [url, setUrl] = useState('');
  const [language, setLanguage] = useState('en');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await verifyProduct(url, language);
      setResult(data);
    } catch (err) {
      setError(err.message || 'Failed to verify product');
    } finally {
      setLoading(false);
    }
  };

  const getRiskColor = (riskLevel) => {
    switch (riskLevel) {
      case 'low':
        return '#10b981';
      case 'medium':
        return '#f59e0b';
      case 'high':
        return '#ef4444';
      default:
        return '#6b7280';
    }
  };

  const getRiskLabel = (riskLevel) => {
    switch (riskLevel) {
      case 'low':
        return language === 'hi' ? 'कम जोखिम' : 'Low Risk';
      case 'medium':
        return language === 'hi' ? 'मध्यम जोखिम' : 'Medium Risk';
      case 'high':
        return language === 'hi' ? 'उच्च जोखिम' : 'High Risk';
      default:
        return language === 'hi' ? 'अज्ञात' : 'Unknown';
    }
  };

  return (
    <div className="App">
      <div className="container">
        <header className="header">
          <h1>🔒 TrustChain</h1>
          <p>{language === 'hi' ? 'AI-संचालित उत्पाद सत्यापन' : 'AI-Powered Product Verification'}</p>
        </header>

        <div className="language-selector">
          <button
            className={language === 'en' ? 'active' : ''}
            onClick={() => setLanguage('en')}
          >
            English
          </button>
          <button
            className={language === 'hi' ? 'active' : ''}
            onClick={() => setLanguage('hi')}
          >
            हिंदी
          </button>
        </div>

        <form onSubmit={handleSubmit} className="form">
          <div className="input-group">
            <input
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder={language === 'hi' ? 'उत्पाद URL दर्ज करें...' : 'Enter product URL...'}
              required
              disabled={loading}
            />
            <button type="submit" disabled={loading || !url}>
              {loading ? (language === 'hi' ? 'जांच रहे हैं...' : 'Verifying...') : (language === 'hi' ? 'सत्यापित करें' : 'Verify')}
            </button>
          </div>
        </form>

        {loading && (
          <div className="loading">
            <div className="spinner"></div>
            <p>{language === 'hi' ? 'उत्पाद का विश्लेषण कर रहे हैं...' : 'Analyzing product...'}</p>
          </div>
        )}

        {error && (
          <div className="error">
            <h3>❌ {language === 'hi' ? 'त्रुटि' : 'Error'}</h3>
            <p>{error}</p>
          </div>
        )}

        {result && (
          <div className="result">
            <div className="risk-badge" style={{ backgroundColor: getRiskColor(result.risk_level) }}>
              {getRiskLabel(result.risk_level)}
            </div>

            <div className="scores">
              <div className="score-card">
                <h3>{language === 'hi' ? 'उत्पाद स्कोर' : 'Product Score'}</h3>
                <div className="score-value" style={{ color: result.product_trust_score >= 70 ? '#10b981' : result.product_trust_score >= 40 ? '#f59e0b' : '#ef4444' }}>
                  {result.product_trust_score.toFixed(1)}
                </div>
                <div className="score-bar">
                  <div className="score-fill" style={{ width: `${result.product_trust_score}%`, backgroundColor: result.product_trust_score >= 70 ? '#10b981' : result.product_trust_score >= 40 ? '#f59e0b' : '#ef4444' }}></div>
                </div>
              </div>

              <div className="score-card">
                <h3>{language === 'hi' ? 'विक्रेता स्कोर' : 'Seller Score'}</h3>
                <div className="score-value" style={{ color: result.seller_trust_score >= 70 ? '#10b981' : result.seller_trust_score >= 40 ? '#f59e0b' : '#ef4444' }}>
                  {result.seller_trust_score.toFixed(1)}
                </div>
                <div className="score-bar">
                  <div className="score-fill" style={{ width: `${result.seller_trust_score}%`, backgroundColor: result.seller_trust_score >= 70 ? '#10b981' : result.seller_trust_score >= 40 ? '#f59e0b' : '#ef4444' }}></div>
                </div>
              </div>
            </div>

            <div className="confidence">
              <span>{language === 'hi' ? 'विश्वास स्तर:' : 'Confidence:'}</span>
              <strong>{(result.confidence * 100).toFixed(0)}%</strong>
            </div>

            <div className="explanation">
              <h3>{language === 'hi' ? 'विश्लेषण' : 'Analysis'}</h3>
              <p>{result.explanation}</p>
            </div>

            {result.red_flags && result.red_flags.length > 0 && (
              <div className="red-flags">
                <h3>🚩 {language === 'hi' ? 'चेतावनी संकेत' : 'Red Flags'}</h3>
                <ul>
                  {result.red_flags.map((flag, index) => (
                    <li key={index}>{flag}</li>
                  ))}
                </ul>
              </div>
            )}

            {result.recommendations && result.recommendations.length > 0 && (
              <div className="recommendations">
                <h3>💡 {language === 'hi' ? 'सिफारिशें' : 'Recommendations'}</h3>
                <ul>
                  {result.recommendations.map((rec, index) => (
                    <li key={index}>{rec}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
