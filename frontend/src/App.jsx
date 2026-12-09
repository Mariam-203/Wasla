
import { useState, useEffect, useCallback } from 'react'
import {
  LayoutDashboard, Sprout, TrendingUp, ShoppingCart, Truck,
  BarChart3, Settings, Bell, Search, ArrowUpRight, MapPin,
  CalendarDays, ChevronDown, Leaf, Package, Wallet, Clock,
  Menu, X, Wheat, CircleHelp, RefreshCw, Plus, Save,
} from 'lucide-react'

import './App.css'
import { getRecommendations, getForecast, getLots } from './services/api'

const navigation = [
  { name: 'Overview', icon: LayoutDashboard },
  { name: 'My Crops', icon: Sprout },
  { name: 'Price Forecast', icon: TrendingUp },
  { name: 'Buyer Matching', icon: ShoppingCart },
  { name: 'Transportation', icon: Truck },
  { name: 'Analytics', icon: BarChart3 },
]

const initialLotForm = {
  crop: 'Tomato',
  quantity_kg: '1500',
  grade: 'A',
  origin: 'Beheira',
  destination: 'El Obour Market',
  harvest_date: new Date().toISOString().slice(0, 10),
  delivery_deadline_hours: '24',
}

function App() {
  const [activePage, setActivePage] = useState('Overview')
  const [menuOpen, setMenuOpen] = useState(false)

  const [buyers, setBuyers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [forecast, setForecast] = useState(null)
  const [forecastLoading, setForecastLoading] = useState(true)
  const [forecastError, setForecastError] = useState(null)

  const [lots, setLots] = useState([])
  const [lotsLoading, setLotsLoading] = useState(false)
  const [lotsError, setLotsError] = useState(null)

  // Crop registration
  const [showLotForm, setShowLotForm] = useState(false)
  const [savingLot, setSavingLot] = useState(false)
  const [lotFormError, setLotFormError] = useState(null)
  const [lotForm, setLotForm] = useState(initialLotForm)

  const fetchLots = useCallback(async () => {
    try {
      setLotsLoading(true)
      setLotsError(null)
      const data = await getLots()
      setLots(Array.isArray(data) ? data : (data.lots || []))
    } catch (err) {
      console.error('Failed to fetch crop lots:', err)
      setLotsError(err.message)
    } finally {
      setLotsLoading(false)
    }
  }, [])

  const handleLotSubmit = async (e) => {
    e.preventDefault()

    try {
      setSavingLot(true)
      setLotFormError(null)

      const response = await fetch('http://127.0.0.1:8000/lots', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...lotForm,
          quantity_kg: Number(lotForm.quantity_kg),
          delivery_deadline_hours: Number(lotForm.delivery_deadline_hours),
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : JSON.stringify(data.detail || 'Failed to register crop lot.')
        )
      }

      await fetchLots()
      setLotForm(initialLotForm)
      setShowLotForm(false)
      alert('Crop lot registered successfully!')
    } catch (err) {
      setLotFormError(err.message)
    } finally {
      setSavingLot(false)
    }
  }

  useEffect(() => {
    if (activePage === 'My Crops' || activePage === 'Transportation') {
      fetchLots()
    }
  }, [activePage, fetchLots])

  useEffect(() => {
    async function fetchBuyers() {
      try {
        setLoading(true)
        setError(null)
        const data = await getRecommendations()
        setBuyers(data.status === 'success' ? (data.recommendations || []) : [])
      } catch (err) {
        console.error('Failed to fetch buyers:', err)
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }
    fetchBuyers()
  }, [])

  useEffect(() => {
    async function fetchForecast() {
      try {
        setForecastLoading(true)
        setForecastError(null)
        const data = await getForecast()
        setForecast(data)
      } catch (err) {
        console.error('Failed to fetch forecast:', err)
        setForecastError(err.message)
      } finally {
        setForecastLoading(false)
      }
    }
    fetchForecast()
  }, [])

  const navigate = (page) => {
    setActivePage(page)
    setMenuOpen(false)
  }

  const bestBuyer = buyers.length ? buyers[0] : null
  const latestPrice = forecast?.last_observed_price
  const latestMonth = forecast?.last_observed_month

  const forecastChartData = forecast
    ? [
        { month: latestMonth, value: latestPrice, type: 'historical' },
        ...(forecast.forecast || []).map((item) => ({
          month: item.forecast_month,
          value: item.predicted_price,
          low: item.indicative_low,
          high: item.indicative_high,
          type: 'future',
        })),
      ]
    : []

  const formatMonth = (month) => {
    if (!month) return ''
    const [year, monthNumber] = month.split('-')
    return new Date(Number(year), Number(monthNumber) - 1)
      .toLocaleString('en-US', { month: 'short' })
  }

  const totalQuantity = lots.reduce(
    (sum, lot) => sum + Number(lot.quantity_kg || 0), 0
  )

  const refreshForecast = async () => {
    try {
      setForecastLoading(true)
      setForecastError(null)
      setForecast(await getForecast())
    } catch (err) {
      setForecastError(err.message)
    } finally {
      setForecastLoading(false)
    }
  }

  const refreshBuyers = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await getRecommendations()
      setBuyers(data.status === 'success' ? (data.recommendations || []) : [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app-shell">
      {/* SIDEBAR */}
      <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-icon"><Sprout size={25} /></div>
          <div>
            <h2>WASLA<span>.</span></h2>
            <p>AGRICULTURAL INTELLIGENCE</p>
          </div>
          <button className="mobile-close" onClick={() => setMenuOpen(false)}>
            <X size={20} />
          </button>
        </div>

        <div className="sidebar-label">WORKSPACE</div>

        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon
            return (
              <button
                key={item.name}
                className={`nav-item ${activePage === item.name ? 'active' : ''}`}
                onClick={() => navigate(item.name)}
              >
                <Icon size={19} />
                <span>{item.name}</span>
                {item.name === 'Buyer Matching' && (
                  <span className="nav-count">{buyers.length}</span>
                )}
              </button>
            )
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="help-card">
            <div className="help-icon"><CircleHelp size={20} /></div>
            <h4>Need assistance?</h4>
            <p>We're here to help you make better decisions.</p>
            <button onClick={() => alert('WASLA Support coming soon!')}>
              Get Support <ArrowUpRight size={15} />
            </button>
          </div>

          <button className="nav-item settings-item" onClick={() => navigate('Settings')}>
            <Settings size={19} /><span>Settings</span>
          </button>

          <div className="sidebar-footer">
            <div className="avatar">AR</div>
            <div className="user-info">
              <strong>Abdelrahman</strong>
              <span>Farmer Account</span>
            </div>
            <ChevronDown size={17} />
          </div>
        </div>
      </aside>

      {menuOpen && (
        <div className="sidebar-overlay" onClick={() => setMenuOpen(false)} />
      )}

      {/* MAIN CONTENT */}
      <main className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <button className="mobile-menu" onClick={() => setMenuOpen(true)}>
              <Menu size={22} />
            </button>
            <div className="breadcrumb">
              <span>Workspace</span>
              <span className="breadcrumb-divider">/</span>
              <strong>{activePage}</strong>
            </div>
          </div>

          <div className="topbar-right">
            <div className="search-box">
              <Search size={17} />
              <input placeholder="Search anything..." />
              <span>⌘ K</span>
            </div>
            <button className="notification-btn"><Bell size={19} /><i /></button>
            <div className="topbar-avatar">AR</div>
          </div>
        </header>

        <div className="dashboard-container">

          {/* MY CROPS */}
          {activePage === 'My Crops' ? (
            <>
              <section className="welcome-section">
                <div>
                  <div className="welcome-label"><span className="status-dot" /> FARM MANAGEMENT</div>
                  <h1>My Crops</h1>
                  <p>Manage and track all your registered crop lots.</p>
                </div>

                <div className="crop-actions">
                  <button
                    className="register-lot-button"
                    onClick={() => {
                      setShowLotForm(!showLotForm)
                      setLotFormError(null)
                    }}
                  >
                    <Plus size={17} />
                    Register New Lot
                  </button>

                  <button className="date-button" onClick={fetchLots} disabled={lotsLoading}>
                    <RefreshCw size={16} />
                    {lotsLoading ? 'Refreshing...' : 'Refresh Data'}
                  </button>
                </div>
              </section>

              {/* REGISTER CROP FORM */}
              {showLotForm && (
                <section className="panel crop-registration-panel">
                  <div className="panel-header">
                    <div>
                      <span className="section-eyebrow">FARM INVENTORY</span>
                      <h3>Register New Crop Lot</h3>
                      <p>Enter your crop and delivery information.</p>
                    </div>
                    <div className="insight-icon"><Sprout size={20} /></div>
                  </div>

                  <form onSubmit={handleLotSubmit}>
                    <div className="crop-form-grid">
                      <label>
                        Crop
                        <select
                          value={lotForm.crop}
                          onChange={(e) => setLotForm({ ...lotForm, crop: e.target.value })}
                          required
                        >
                          <option value="Tomato">Tomato</option>
                          <option value="Potato">Potato</option>
                          <option value="Onion">Onion</option>
                          <option value="Wheat">Wheat</option>
                          <option value="Orange">Orange</option>
                          <option value="Grapes">Grapes</option>
                          <option value="Strawberry">Strawberry</option>
                        </select>
                      </label>

                      <label>
                        Quantity (KG)
                        <input
                          type="number"
                          min="0.1"
                          step="0.1"
                          value={lotForm.quantity_kg}
                          onChange={(e) => setLotForm({ ...lotForm, quantity_kg: e.target.value })}
                          required
                        />
                      </label>

                      <label>
                        Grade
                        <select
                          value={lotForm.grade}
                          onChange={(e) => setLotForm({ ...lotForm, grade: e.target.value })}
                          required
                        >
                          <option value="A">Grade A</option>
                          <option value="B">Grade B</option>
                          <option value="C">Grade C</option>
                        </select>
                      </label>

                      <label>
                        Farm Origin
                        <input
                          type="text"
                          value={lotForm.origin}
                          onChange={(e) => setLotForm({ ...lotForm, origin: e.target.value })}
                          required
                        />
                      </label>

                      <label>
                        Destination
                        <input
                          type="text"
                          value={lotForm.destination}
                          onChange={(e) => setLotForm({ ...lotForm, destination: e.target.value })}
                          required
                        />
                      </label>

                      <label>
                        Harvest Date
                        <input
                          type="date"
                          value={lotForm.harvest_date}
                          onChange={(e) => setLotForm({ ...lotForm, harvest_date: e.target.value })}
                          required
                        />
                      </label>

                      <label>
                        Delivery Deadline (Hours)
                        <input
                          type="number"
                          min="1"
                          value={lotForm.delivery_deadline_hours}
                          onChange={(e) => setLotForm({ ...lotForm, delivery_deadline_hours: e.target.value })}
                          required
                        />
                      </label>
                    </div>

                    {lotFormError && (
                      <div className="lot-form-error">{lotFormError}</div>
                    )}

                    <div className="crop-form-actions">
                      <button
                        type="button"
                        className="date-button"
                        disabled={savingLot}
                        onClick={() => {
                          setShowLotForm(false)
                          setLotFormError(null)
                        }}
                      >
                        Cancel
                      </button>
                      <button type="submit" className="register-lot-button" disabled={savingLot}>
                        <Save size={17} />
                        {savingLot ? 'Registering...' : 'Register Crop Lot'}
                      </button>
                    </div>
                  </form>
                </section>
              )}

              <section className="stats-grid">
                <div className="stat-card">
                  <div className="stat-top"><span>Total Registered Lots</span><div className="stat-icon green"><Package size={19} /></div></div>
                  <h2>{lots.length}</h2>
                  <div className="stat-bottom"><span>Registered crop shipments</span></div>
                </div>
                <div className="stat-card">
                  <div className="stat-top"><span>Total Quantity</span><div className="stat-icon blue"><Wheat size={19} /></div></div>
                  <h2>{totalQuantity.toLocaleString('en-US')}<small> kg</small></h2>
                  <div className="stat-bottom"><span>Across all registered lots</span></div>
                </div>
                <div className="stat-card">
                  <div className="stat-top"><span>Crop Types</span><div className="stat-icon orange"><Sprout size={19} /></div></div>
                  <h2>{new Set(lots.map((lot) => lot.crop)).size}</h2>
                  <div className="stat-bottom"><span>Different crop varieties</span></div>
                </div>
              </section>

              <section className="panel buyers-panel">
                <div className="panel-header">
                  <div>
                    <span className="section-eyebrow">FARM INVENTORY</span>
                    <h3>Registered Crop Lots</h3>
                    <p>Your saved agricultural shipments.</p>
                  </div>
                </div>

                {lotsLoading ? (
                  <div className="lots-message"><RefreshCw size={25} /><p>Loading crop lots...</p></div>
                ) : lotsError ? (
                  <div className="lots-message">
                    <CircleHelp size={30} /><h3>Unable to load crop lots</h3><p>{lotsError}</p>
                    <button className="view-all-button" onClick={fetchLots}>Try Again <RefreshCw size={15} /></button>
                  </div>
                ) : lots.length === 0 ? (
                  <div className="lots-message">
                    <Sprout size={35} />
                    <h3>No crop lots registered yet</h3>
                    <p>Register your first crop lot to start managing your farm inventory.</p>
                    <button className="view-all-button" onClick={() => setShowLotForm(true)}>
                      <Plus size={16} /> Register Your First Lot
                    </button>
                  </div>
                ) : (
                  <div className="table-wrapper">
                    <table className="lots-table">
                      <thead>
                        <tr><th>LOT ID</th><th>CROP</th><th>QUANTITY</th><th>GRADE</th><th>ORIGIN</th><th>HARVEST DATE</th></tr>
                      </thead>
                      <tbody>
                        {lots.map((lot) => (
                          <tr key={lot.lot_id}>
                            <td><strong>{lot.lot_id}</strong></td>
                            <td><div className="buyer-name"><div className="buyer-avatar"><Sprout size={15} /></div><strong>{lot.crop}</strong></div></td>
                            <td className="price-cell">{Number(lot.quantity_kg).toLocaleString('en-US')} kg</td>
                            <td><span className="grade-tag">{lot.grade}</span></td>
                            <td><div className="table-location"><MapPin size={14} />{lot.origin}</div></td>
                            <td>{lot.harvest_date}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                <div className="table-footer">
                  <span>Showing {lots.length} registered lots</span>
                  <span>Data retrieved from WASLA API</span>
                </div>
              </section>

              <footer className="dashboard-footer">
                <div className="footer-brand"><Sprout size={17} /><strong>WASLA</strong><span>Connecting Agriculture. Empowering Farmers.</span></div>
                <span>© 2026 WASLA · AI-Powered Agricultural Intelligence</span>
              </footer>
            </>

          ) : activePage === 'Price Forecast' ? (
            <>
              <section className="welcome-section">
                <div>
                  <div className="welcome-label"><span className="status-dot" /> MARKET INTELLIGENCE</div>
                  <h1>Price Forecast</h1>
                  <p>Explore historical prices and indicative market forecasts to support better selling decisions.</p>
                </div>
                <button className="date-button" onClick={refreshForecast} disabled={forecastLoading}>
                  <RefreshCw size={16} />{forecastLoading ? 'Refreshing...' : 'Refresh Forecast'}
                </button>
              </section>

              <section className="forecast-stats">
                <div className="panel forecast-stat-card">
                  <span>LAST OBSERVED PRICE</span>
                  <h2>{forecastLoading ? '...' : latestPrice != null ? Number(latestPrice).toFixed(2) : '—'}<small> EGP/kg</small></h2>
                  <p>{latestMonth || 'Observation date unavailable'}</p>
                </div>
                <div className="panel forecast-stat-card">
                  <span>NEXT MONTH FORECAST</span>
                  <h2>{forecastLoading ? '...' : forecast?.forecast?.[0]?.predicted_price != null ? Number(forecast.forecast[0].predicted_price).toFixed(2) : '—'}<small> EGP/kg</small></h2>
                  <p>Indicative predicted retail price</p>
                </div>
                <div className="panel forecast-stat-card">
                  <span>INDICATIVE PRICE RANGE</span>
                  <h2 className="forecast-range-value">
                    {forecast?.forecast?.[0]?.indicative_low != null && forecast?.forecast?.[0]?.indicative_high != null
                      ? `${Number(forecast.forecast[0].indicative_low).toFixed(2)} – ${Number(forecast.forecast[0].indicative_high).toFixed(2)}`
                      : '—'}
                  </h2>
                  <p>Expected range · EGP/kg</p>
                </div>
              </section>

              <section className="panel forecast-main-panel">
                <div className="panel-header">
                  <div><span className="section-eyebrow">PRICE ANALYSIS</span><h3>Historical & Predicted Prices</h3><p>Monthly retail price outlook · EGP/kg</p></div>
                  <span className="baseline-badge">{forecast?.model_name === 'last_value_baseline' ? 'Baseline Forecast' : '3 Months Forecast'}</span>
                </div>

                <div className="chart forecast-page-chart">
                  {forecastLoading ? <p>Loading forecast data...</p>
                    : forecastError ? <div className="lots-message"><CircleHelp size={28} /><h3>Unable to load forecast</h3><p>{forecastError}</p></div>
                    : forecastChartData.length === 0 ? <p>No forecast data available.</p>
                    : <>
                      <div className="chart-grid"><span>40</span><span>30</span><span>20</span><span>10</span></div>
                      <div className="chart-bars">
                        {forecastChartData.filter((item) => item.value != null && Number.isFinite(Number(item.value))).map((item, index) => {
                          const value = Number(item.value)
                          const height = Math.max(5, Math.min((value / 45) * 100, 100))
                          return (
                            <div className="chart-column" key={`${item.month || 'period'}-${index}`}>
                              <span className="chart-price">{value.toFixed(2)}</span>
                              <div className={`chart-bar ${item.type === 'future' ? 'future-bar' : ''}`} style={{ height: `${height}%` }} title={`${value.toFixed(2)} EGP/kg`} />
                              <span className="chart-month">{formatMonth(item.month)}</span>
                              <span className={`chart-range ${item.type === 'historical' ? 'historical-label' : ''}`}>
                                {item.type === 'future' && item.low != null && item.high != null ? `${Number(item.low).toFixed(1)}–${Number(item.high).toFixed(1)}` : 'Actual'}
                              </span>
                            </div>
                          )
                        })}
                      </div>
                    </>}
                </div>

                <div className="chart-legend">
                  <span><i className="legend-actual" />Historical price</span>
                  <span><i className="legend-forecast" />Forecast price</span>
                  <span><i className="legend-range" />Indicative range</span>
                </div>
              </section>

              <section className="panel forecast-information">
                <div className="panel-header">
                  <div><span className="section-eyebrow">DATA TRANSPARENCY</span><h3>About This Forecast</h3></div>
                  <div className="insight-icon"><Leaf size={20} /></div>
                </div>
                <p>{forecast?.caveat || 'This forecast is based on historical monthly prices and is not a live market quote.'}</p>
                <div className="forecast-source-grid">
                  <div><span>DATA SOURCE</span><strong>{forecast?.data_source || 'FAO FPMA'}</strong></div>
                  <div><span>COUNTRY</span><strong>{forecast?.country || 'Egypt'}</strong></div>
                  <div><span>MARKET</span><strong>{forecast?.market || 'National Average'}</strong></div>
                  <div><span>PRICE TYPE</span><strong>{forecast?.price_type || 'RETAIL'}</strong></div>
                </div>
                <div className="insight-disclaimer"><span>!</span>These are indicative national retail price estimates, not guaranteed farmgate or wholesale selling prices.</div>
              </section>

              <footer className="dashboard-footer">
                <div className="footer-brand"><Sprout size={17} /><strong>WASLA</strong><span>Connecting Agriculture. Empowering Farmers.</span></div>
                <span>© 2026 WASLA · AI-Powered Agricultural Intelligence</span>
              </footer>
            </>

          ) : activePage === 'Buyer Matching' ? (
            <>
              <section className="welcome-section">
                <div>
                  <div className="welcome-label"><span className="status-dot" /> SMART BUYER DISCOVERY</div>
                  <h1>Buyer Matching</h1>
                  <p>Compare potential buyers and identify the strongest selling opportunity for your crop.</p>
                </div>
                <button className="date-button" disabled={loading} onClick={refreshBuyers}>
                  <RefreshCw size={16} />{loading ? 'Refreshing...' : 'Refresh Buyers'}
                </button>
              </section>

              <section className="stats-grid buyer-stats-grid">
                <div className="stat-card"><div className="stat-top"><span>Matched Buyers</span><div className="stat-icon green"><ShoppingCart size={19} /></div></div><h2>{loading ? '...' : buyers.length}</h2><div className="stat-bottom"><span>Potential matching opportunities</span></div></div>
                <div className="stat-card"><div className="stat-top"><span>Best Offer / KG</span><div className="stat-icon blue"><TrendingUp size={19} /></div></div><h2>{loading ? '...' : bestBuyer ? Number(bestBuyer.price_per_kg).toFixed(2) : '—'}<small> EGP</small></h2><div className="stat-bottom"><span>Top ranked buyer's offer</span></div></div>
                <div className="stat-card"><div className="stat-top"><span>Highest Net Return</span><div className="stat-icon purple"><Wallet size={19} /></div></div><h2>{loading ? '...' : bestBuyer ? Number(bestBuyer.net_return).toLocaleString('en-US') : '—'}<small> EGP</small></h2><div className="stat-bottom"><span>After estimated costs</span></div></div>
              </section>

              <section className="panel buyers-panel buyer-matching-panel">
                <div className="panel-header">
                  <div><span className="section-eyebrow">MATCHING RESULTS</span><h3>Recommended Buyers</h3><p>Buyers ranked by estimated net return.</p></div>
                  <span className="baseline-badge">{buyers.length} Opportunities</span>
                </div>
                {loading ? <div className="lots-message"><RefreshCw size={25} /><p>Finding the best buyers for your crops...</p></div>
                  : error ? <div className="lots-message"><CircleHelp size={30} /><h3>Unable to load buyer recommendations</h3><p>{error}</p><button className="view-all-button" onClick={refreshBuyers}>Try Again</button></div>
                  : buyers.length === 0 ? <div className="lots-message"><ShoppingCart size={35} /><h3>No matching buyers found</h3><p>Try refreshing to check for available opportunities.</p></div>
                  : <div className="buyers-table-wrapper"><table className="buyers-table">
                    <thead><tr><th>RANK</th><th>BUYER</th><th>OFFER / KG</th><th>LOCATION</th><th>EST. NET RETURN</th><th>STATUS</th></tr></thead>
                    <tbody>{buyers.map((buyer, index) => (
                      <tr key={buyer.buyer_id || index}>
                        <td><span className={`buyer-rank ${index === 0 ? 'top-rank' : ''}`}>#{index + 1}</span></td>
                        <td><div className="buyer-name"><div className={`buyer-avatar buyer-${index}`}>{(buyer.buyer_name || 'B').charAt(0)}</div><strong>{buyer.buyer_name || 'Unknown Buyer'}</strong></div></td>
                        <td className="price-cell">{Number(buyer.price_per_kg || 0).toFixed(2)} EGP</td>
                        <td><div className="table-location"><MapPin size={14} />{buyer.location || 'Not specified'}{buyer.distance_km != null ? ` · ${buyer.distance_km} km` : ''}</div></td>
                        <td className="return-cell">{Number(buyer.net_return || 0).toLocaleString('en-US')} EGP</td>
                        <td><span className={`buyer-tag ${index === 0 ? 'best-tag' : ''}`}>{index === 0 ? 'Best Match' : 'Matched'}</span></td>
                      </tr>
                    ))}</tbody>
                  </table></div>}
                <div className="table-footer"><span>Showing {buyers.length} potential buyers</span><span>Ranked by estimated net return</span></div>
              </section>

              <section className="panel buyer-info-panel">
                <div className="panel-header"><div><span className="section-eyebrow">HOW IT WORKS</span><h3>Smart Buyer Matching</h3></div><div className="insight-icon"><Leaf size={20} /></div></div>
                <div className="buyer-info-grid">
                  <div><div className="buyer-info-icon"><ShoppingCart size={20} /></div><strong>Buyer Compatibility</strong><p>Potential buyers are evaluated against crop availability and their requirements.</p></div>
                  <div><div className="buyer-info-icon"><MapPin size={20} /></div><strong>Location & Distance</strong><p>Compare buyer locations and estimated distances to understand delivery opportunities.</p></div>
                  <div><div className="buyer-info-icon"><Wallet size={20} /></div><strong>Estimated Net Return</strong><p>Compare estimated returns after considering the costs included in the demo calculation.</p></div>
                </div>
                <div className="insight-disclaimer"><span>!</span>Buyer offers are illustrative demo data and do not represent verified live market offers.</div>
              </section>

              <footer className="dashboard-footer"><div className="footer-brand"><Sprout size={17} /><strong>WASLA</strong><span>Connecting Agriculture. Empowering Farmers.</span></div><span>© 2026 WASLA · AI-Powered Agricultural Intelligence</span></footer>
            </>

          ) : activePage === 'Transportation' ? (
            <>
              <section className="welcome-section">
                <div><div className="welcome-label"><span className="status-dot" /> LOGISTICS MANAGEMENT</div><h1>Transportation</h1><p>Manage your agricultural shipments, review delivery routes, and prepare your crop lots for transportation.</p></div>
                <button className="date-button" onClick={fetchLots} disabled={lotsLoading}><RefreshCw size={16} />{lotsLoading ? 'Refreshing...' : 'Refresh Shipments'}</button>
              </section>

              <section className="stats-grid">
                <div className="stat-card"><div className="stat-top"><span>Registered Shipments</span><div className="stat-icon green"><Truck size={19} /></div></div><h2>{lotsLoading ? '...' : lots.length}</h2><div className="stat-bottom"><span>Crop lots available for dispatch</span></div></div>
                <div className="stat-card"><div className="stat-top"><span>Total Cargo Weight</span><div className="stat-icon blue"><Package size={19} /></div></div><h2>{lotsLoading ? '...' : totalQuantity.toLocaleString('en-US')}<small> kg</small></h2><div className="stat-bottom"><span>Total registered cargo quantity</span></div></div>
                <div className="stat-card"><div className="stat-top"><span>Pending Dispatch</span><div className="stat-icon orange"><Clock size={19} /></div></div><h2>{lotsLoading ? '...' : lots.length}</h2><div className="stat-bottom"><span>Awaiting transportation arrangements</span></div></div>
              </section>

              <section className="panel buyers-panel">
                <div className="panel-header"><div><span className="section-eyebrow">LOGISTICS OVERVIEW</span><h3>Shipment Management</h3><p>Review registered crop shipments and their delivery information.</p></div><span className="baseline-badge">{lots.length} Shipments</span></div>
                {lotsLoading ? <div className="lots-message"><RefreshCw size={25} /><p>Loading transportation data...</p></div>
                  : lotsError ? <div className="lots-message"><CircleHelp size={30} /><h3>Unable to load shipments</h3><p>{lotsError}</p><button className="view-all-button" onClick={fetchLots}>Try Again <RefreshCw size={15} /></button></div>
                  : lots.length === 0 ? <div className="lots-message"><Truck size={38} /><h3>No shipments available</h3><p>Register a crop lot first, and its transportation information will appear here.</p><button className="view-all-button" onClick={() => navigate('My Crops')}>Go to My Crops <ArrowUpRight size={16} /></button></div>
                  : <div className="table-wrapper"><table className="lots-table">
                    <thead><tr><th>SHIPMENT</th><th>CROP</th><th>QUANTITY</th><th>ROUTE</th><th>DELIVERY DEADLINE</th><th>STATUS</th></tr></thead>
                    <tbody>{lots.map((lot) => (
                      <tr key={lot.lot_id}>
                        <td><strong>{lot.lot_id}</strong></td>
                        <td><div className="buyer-name"><div className="buyer-avatar"><Sprout size={15} /></div><strong>{lot.crop}</strong></div></td>
                        <td className="price-cell">{Number(lot.quantity_kg || 0).toLocaleString('en-US')} kg</td>
                        <td><div className="transport-route"><div className="table-location"><MapPin size={14} />{lot.origin || 'Not specified'}</div><div className="route-arrow">↓</div><div className="table-location"><MapPin size={14} />{lot.destination || 'Destination not specified'}</div></div></td>
                        <td><div className="transport-deadline"><Clock size={14} />{lot.delivery_deadline_hours != null ? `${lot.delivery_deadline_hours} hours` : 'Not specified'}</div></td>
                        <td><span className="transport-status">Awaiting Dispatch</span></td>
                      </tr>
                    ))}</tbody>
                  </table></div>}
                <div className="table-footer"><span>Showing {lots.length} registered shipments</span><span>Data retrieved from WASLA API</span></div>
              </section>

              <section className="panel transport-info-panel">
                <div className="panel-header"><div><span className="section-eyebrow">DELIVERY WORKFLOW</span><h3>How Transportation Works</h3><p>From crop registration to final delivery.</p></div><div className="insight-icon"><Truck size={20} /></div></div>
                <div className="transport-steps-grid">
                  <div className="transport-step"><div className="transport-step-icon"><Package size={21} /></div><span className="transport-step-number">STEP 01</span><strong>Register Shipment</strong><p>Add your crop quantity, origin, destination, and delivery requirements.</p></div>
                  <div className="transport-step"><div className="transport-step-icon"><Truck size={21} /></div><span className="transport-step-number">STEP 02</span><strong>Arrange Transportation</strong><p>Review shipment details and prepare the appropriate transportation arrangements.</p></div>
                  <div className="transport-step"><div className="transport-step-icon"><MapPin size={21} /></div><span className="transport-step-number">STEP 03</span><strong>Deliver Your Crops</strong><p>Transport your agricultural products to their intended destination.</p></div>
                </div>
                <div className="insight-disclaimer"><span>!</span>Transportation providers, live vehicle tracking, and actual delivery statuses are not connected yet. Shipment statuses currently indicate pending dispatch.</div>
              </section>

              <footer className="dashboard-footer"><div className="footer-brand"><Sprout size={17} /><strong>WASLA</strong><span>Connecting Agriculture. Empowering Farmers.</span></div><span>© 2026 WASLA · AI-Powered Agricultural Intelligence</span></footer>
            </>

          ) : activePage === 'Overview' ? (
            <>
              <section className="welcome-section">
                <div>
                  <div className="welcome-label"><span className="status-dot" /> YOUR FARM INTELLIGENCE HUB</div>
                  <h1>Good evening, Abdelrahman <span>👋</span></h1>
                  <p>Here's what's happening with your crops and market opportunities.</p>
                </div>
                <button className="date-button"><CalendarDays size={17} />December 08, 2026<ChevronDown size={15} /></button>
              </section>

              <section className="location-banner">
                <div className="location-icon"><MapPin size={20} /></div>
                <div><span>YOUR FARM LOCATION</span><strong>Beheira Governorate, Egypt</strong></div>
                <div className="location-divider" />
                <div><span>ACTIVE CROP</span><strong><Wheat size={15} /> Tomatoes</strong></div>
                <div className="location-right"><span className="live-indicator" />Demo Environment</div>
              </section>

              <section className="stats-grid">
                <div className="stat-card"><div className="stat-top"><span>Available Quantity</span><div className="stat-icon green"><Package size={19} /></div></div><h2>1,500 <small>kg</small></h2><div className="stat-bottom"><span className="stat-neutral">Grade A</span><span>Current lot</span></div></div>
                <div className="stat-card"><div className="stat-top"><span>Latest Observed Price</span><div className="stat-icon blue"><TrendingUp size={19} /></div></div><h2>{forecastLoading ? '...' : latestPrice != null ? Number(latestPrice).toFixed(2) : '—'}<small> EGP/kg</small></h2><div className="stat-bottom"><span className="stat-neutral">{latestMonth || 'Unavailable'}</span><span>FAO FPMA · Retail</span></div></div>
                <div className="stat-card"><div className="stat-top"><span>Potential Buyers</span><div className="stat-icon orange"><ShoppingCart size={19} /></div></div><h2>{loading ? '...' : String(buyers.length).padStart(2, '0')}<small> buyers</small></h2><div className="stat-bottom"><span className="stat-positive">{loading ? 'Loading...' : error ? 'Unavailable' : 'Matched'}</span><span>Demo offers</span></div></div>
                <div className="stat-card"><div className="stat-top"><span>Best Estimated Return</span><div className="stat-icon purple"><Wallet size={19} /></div></div><h2>{loading ? '...' : bestBuyer ? Number(bestBuyer.net_return).toLocaleString('en-US') : '—'}<small> EGP</small></h2><div className="stat-bottom"><span className="stat-positive"><ArrowUpRight size={14} /> Best option</span><span>After estimated costs</span></div></div>
              </section>

              <section className="middle-grid">
                <div className="panel forecast-panel">
                  <div className="panel-header">
                    <div><span className="section-eyebrow">MARKET INTELLIGENCE</span><h3>Price Forecast Overview</h3><p>Historical retail price outlook · EGP/kg</p></div>
                    <button className="period-button" onClick={() => navigate('Price Forecast')}>View Forecast <ArrowUpRight size={15} /></button>
                  </div>

                  <div className="forecast-value">
                    <div><h2>{forecastLoading ? 'Loading...' : latestPrice != null ? `${Number(latestPrice).toFixed(2)} ` : '— '}<small>EGP/kg</small></h2><span>Last observed · {latestMonth || 'Unavailable'}</span></div>
                    <span className="baseline-badge">{forecast?.model_name === 'last_value_baseline' ? 'Baseline Forecast' : 'Price Forecast'}</span>
                  </div>

                  <div className="chart">
                    {forecastLoading ? <p>Loading forecast data...</p>
                      : forecastError ? <p>Failed to load forecast: {forecastError}</p>
                      : forecastChartData.length === 0 ? <p>No forecast data available.</p>
                      : <>
                        <div className="chart-grid"><span>40</span><span>30</span><span>20</span><span>10</span></div>
                        <div className="chart-bars">
                          {forecastChartData.filter((item) => item.value != null).map((item, index) => {
                            const value = Number(item.value)
                            const height = Math.max(5, Math.min((value / 45) * 100, 100))
                            return (
                              <div className="chart-column" key={`${item.month}-${index}`}>
                                <span className="chart-price">{value.toFixed(2)}</span>
                                <div className={`chart-bar ${item.type === 'future' ? 'future-bar' : ''}`} style={{ height: `${height}%` }} />
                                <span className="chart-month">{formatMonth(item.month)}</span>
                                <span className={`chart-range ${item.type === 'historical' ? 'historical-label' : ''}`}>{item.type === 'future' && item.low != null && item.high != null ? `${Number(item.low).toFixed(1)}–${Number(item.high).toFixed(1)}` : 'Actual'}</span>
                              </div>
                            )
                          })}
                        </div>
                      </>}
                  </div>

                  <div className="chart-legend"><span><i className="legend-actual" />Historical price</span><span><i className="legend-forecast" />Forecast price</span><span><i className="legend-range" />Indicative range</span></div>
                  <div className="chart-note"><span className="note-dot" /><p>{forecast?.caveat || 'Forecast is based on historical monthly prices and is not a live market quote.'}</p></div>
                  <div className="data-source">Source: {forecast?.data_source || 'FAO FPMA official API'} · {forecast?.country || 'Egypt'} · {forecast?.market || 'National Average'} · {forecast?.price_type || 'RETAIL'}</div>
                </div>

                <div className="panel insight-panel">
                  <div className="panel-header"><div><span className="section-eyebrow">SMART INSIGHTS</span><h3>Market Intelligence</h3></div><div className="insight-icon"><Leaf size={20} /></div></div>
                  <div className="insight-highlight"><div className="insight-highlight-icon"><TrendingUp size={22} /></div><div><strong>Baseline outlook</strong><p>{forecastLoading ? 'Loading forecast...' : forecast ? `Forecast holds at ${forecast.forecast?.[0]?.predicted_price?.toFixed(2) || '—'} EGP/kg.` : 'Forecast unavailable.'}</p></div></div>
                  <div className="insight-list">
                    <div className="insight-row"><div className="insight-row-icon"><MapPin size={17} /></div><div><strong>Closest opportunity</strong><span>Local distributor · 3 km</span></div></div>
                    <div className="insight-row"><div className="insight-row-icon"><Wallet size={17} /></div><div><strong>Highest estimated return</strong><span>{bestBuyer ? bestBuyer.buyer_name : 'Awaiting recommendations'}</span></div></div>
                    <div className="insight-row"><div className="insight-row-icon"><Clock size={17} /></div><div><strong>Delivery requirement</strong><span>Within 8 hours for best offer</span></div></div>
                  </div>
                  <div className="insight-disclaimer"><span>!</span>Demo insights based on illustrative buyer offers and assumptions.</div>
                </div>
              </section>

              <section className="panel buyers-panel">
                <div className="panel-header">
                  <div><span className="section-eyebrow">OPPORTUNITIES</span><h3>Recommended Buyers</h3><p>Buyers ranked by estimated net return for your current lot.</p></div>
                  <button className="view-all-button" onClick={() => navigate('Buyer Matching')}>View all buyers <ArrowUpRight size={16} /></button>
                </div>
                <div className="buyers-table-wrapper">
                  <table className="buyers-table">
                    <thead><tr><th>BUYER</th><th>OFFER / KG</th><th>LOCATION</th><th>GRADE</th><th>EST. NET RETURN</th><th>STATUS</th></tr></thead>
                    <tbody>
                      {loading ? <tr><td colSpan="6">Loading buyer recommendations...</td></tr>
                        : error ? <tr><td colSpan="6">Failed to load buyers: {error}</td></tr>
                        : buyers.length === 0 ? <tr><td colSpan="6">No suitable buyers found.</td></tr>
                        : buyers.map((buyer, index) => (
                          <tr key={buyer.buyer_id || index}>
                            <td><div className="buyer-name"><div className={`buyer-avatar buyer-${index}`}>{(buyer.buyer_name || 'B').charAt(0)}</div><strong>{buyer.buyer_name || 'Unknown Buyer'}</strong></div></td>
                            <td className="price-cell">{Number(buyer.price_per_kg || 0).toFixed(2)} EGP</td>
                            <td><div className="table-location"><MapPin size={14} />{buyer.location || 'Not specified'}{buyer.distance_km != null ? ` · ${buyer.distance_km} km` : ''}</div></td>
                            <td><span className="grade-tag">Grade A</span></td>
                            <td className="return-cell">{Number(buyer.net_return || 0).toLocaleString('en-US')} EGP</td>
                            <td><span className={`buyer-tag ${index === 0 ? 'best-tag' : ''}`}>{index === 0 ? 'Best Net Return' : 'Matched'}</span></td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                </div>
                <div className="table-footer"><span>Showing {buyers.length} matched buyers</span><span>All buyer offers are synthetic demo data.</span></div>
              </section>

              <footer className="dashboard-footer"><div className="footer-brand"><Sprout size={17} /><strong>WASLA</strong><span>Connecting Agriculture. Empowering Farmers.</span></div><span>© 2026 WASLA · AI-Powered Agricultural Intelligence</span></footer>
            </>
          ) : (
            <section className="panel lots-message">
              <Sprout size={35} />
              <h3>{activePage}</h3>
              <p>This workspace section is currently being developed.</p>
              <button className="view-all-button" onClick={() => navigate('Overview')}>Back to Overview <ArrowUpRight size={16} /></button>
            </section>
          )}
        </div>
      </main>
    </div>
  )
}

export default App
