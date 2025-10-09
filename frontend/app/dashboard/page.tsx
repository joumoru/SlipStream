'use client'

import { useEffect, useState } from 'react'
import { apiClient } from '@/lib/api-client'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'

export default function Dashboard() {
  const [recipe, setRecipe] = useState<any>(null)
  const [picks, setPicks] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [screening, setScreening] = useState(false)
  const [checking, setChecking] = useState(false)

  useEffect(() => {
    loadData()
  }, [])

  async function loadData() {
    try {
      setLoading(true)
      setError(null)
      
      // Load active recipe
      const recipesRes = await apiClient.getRecipes()
      if (recipesRes.success && recipesRes.data && recipesRes.data.length > 0) {
        setRecipe(recipesRes.data[0])
      }

      // Load watchlist picks (monitoring + breakout_ready)
      const picksRes = await apiClient.getLatestPicks()
      if (picksRes.success && picksRes.data) {
        setPicks(picksRes.data)
      }

      setLoading(false)
    } catch (err) {
      console.error('Error loading data:', err)
      setError('Failed to load dashboard data')
      setLoading(false)
    }
  }

  async function runScreening() {
    const existingCount = picks.length
    const message = existingCount > 0
      ? `You currently have ${existingCount} stock(s) on your watchlist.\n\nRun next batch of ~25 stocks?\n(Takes ~5 minutes, automatically skips already-screened stocks)`
      : `Screen top 25 stocks by market cap?\n\n(Takes ~5 minutes)\n\nYou can run again to screen more stocks.`
    
    if (!confirm(message)) {
      return
    }
    
    try {
      setScreening(true)
      setError(null)
      
      // Run smart batch screening (50 stocks, auto-excludes already screened)
      const result = await apiClient.runScreening({})
      
      if (result.success) {
        // Reload picks to show new results
        await loadData()
        const newPicks = result.data?.length || 0
        const totalWatchlist = picks.length + newPicks
        
        alert(
          `✅ Screening complete!\n\n` +
          `Found ${newPicks} new stock(s) in consolidation.\n` +
          `Total on watchlist: ${totalWatchlist}\n\n` +
          `💡 Tip: Run again to screen more stocks!\n` +
          `(Each run screens the next 25 by market cap)`
        )
      } else {
        setError(result.error || 'Screening failed')
      }
    } catch (err) {
      console.error('Error running screening:', err)
      setError('Failed to run screening. Check if backend is running.')
    } finally {
      setScreening(false)
    }
  }

  async function checkBreakouts() {
    const monitoringCount = picks.filter(p => p.status === 'monitoring').length
    
    if (monitoringCount === 0) {
      alert('No stocks currently being monitored.\n\nRun screening first to find stocks to monitor.')
      return
    }
    
    if (!confirm(`Check ${monitoringCount} stock(s) for breakouts?\n\nThis checks if any are ready to buy based on:\n• Price > pivot\n• Volume ≥ 1.4x average\n• Trend still intact`)) {
      return
    }
    
    try {
      setChecking(true)
      setError(null)
      
      const result = await apiClient.checkBreakouts()
      
      if (result.success) {
        const { breakouts, still_monitoring, failed } = result.data
        
        // Reload picks to show updated statuses
        await loadData()
        
        // Show results
        let message = `✅ Breakout check complete!\n\n`
        
        if (breakouts.length > 0) {
          message += `🎯 READY TO BUY (${breakouts.length}):\n`
          breakouts.forEach((b: any) => {
            message += `  • ${b.ticker} - $${b.price.toFixed(2)} (${b.volume_multiplier.toFixed(1)}x volume)\n`
          })
          message += `\n`
        }
        
        if (still_monitoring.length > 0) {
          message += `⏳ Still monitoring (${still_monitoring.length}):\n`
          still_monitoring.slice(0, 3).forEach((m: any) => {
            message += `  • ${m.ticker} - $${m.price.toFixed(2)}\n`
          })
          if (still_monitoring.length > 3) {
            message += `  ... and ${still_monitoring.length - 3} more\n`
          }
          message += `\n`
        }
        
        if (failed.length > 0) {
          message += `⚠️ Failed (${failed.length}):\n`
          failed.forEach((f: any) => {
            message += `  • ${f.ticker} - ${f.reason}\n`
          })
        }
        
        alert(message)
      } else {
        setError(result.error || 'Breakout check failed')
      }
    } catch (err) {
      console.error('Error checking breakouts:', err)
      setError('Failed to check breakouts. Check if backend is running.')
    } finally {
      setChecking(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading dashboard...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Card className="max-w-md">
          <CardHeader>
            <CardTitle className="text-red-600">Error</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-gray-700 mb-4">{error}</p>
            <Button onClick={loadData}>Retry</Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex justify-between items-center">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                Slip<span className="text-blue-600">Stream</span>
              </h1>
              <p className="text-sm text-gray-500 mt-1">
                {recipe?.name || 'Loading...'}
              </p>
            </div>
            <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200">
              Connected
            </Badge>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats Overview */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Active Recipe</CardDescription>
              <CardTitle className="text-2xl">{recipe?.name || 'None'}</CardTitle>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Top-3 Picks</CardDescription>
              <CardTitle className="text-2xl">{picks.length}</CardTitle>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Open Positions</CardDescription>
              <CardTitle className="text-2xl">0</CardTitle>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Rule Status</CardDescription>
              <CardTitle className="text-2xl text-green-600">Active</CardTitle>
            </CardHeader>
          </Card>
        </div>

        {/* Top-3 Picks Section */}
        <Card className="mb-8">
          <CardHeader>
            <div className="flex justify-between items-start">
              <div>
                <CardTitle>Watchlist - Stocks to Monitor</CardTitle>
                <CardDescription>
                  Stocks in consolidation, waiting for high-volume breakout
                </CardDescription>
              </div>
              <div className="flex gap-3">
                <Button 
                  onClick={checkBreakouts}
                  disabled={checking || picks.length === 0}
                  className="bg-green-600 hover:bg-green-700"
                >
                  {checking ? 'Checking...' : '🔍 Check for Breakouts'}
                </Button>
                
                <Button 
                  onClick={runScreening} 
                  disabled={screening}
                  className="bg-blue-600 hover:bg-blue-700"
                >
                  {screening ? 'Screening...' : 'Run Screening'}
                </Button>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            {picks.length === 0 ? (
              <div className="text-center py-12">
                <div className="text-gray-400 mb-4">
                  <svg
                    className="mx-auto h-12 w-12"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                    />
                  </svg>
                </div>
                <h3 className="text-lg font-medium text-gray-900 mb-2">
                  No stocks on watchlist
                </h3>
                <p className="text-gray-500 mb-6">
                  Click "Run Screening" to find stocks in consolidation ready to monitor.
                </p>
                <div className="space-y-3">
                  <p className="text-sm text-gray-600">
                    <strong>Note:</strong> The screening engine looks for stocks with:
                  </p>
                  <ul className="text-sm text-left max-w-md mx-auto space-y-1 text-gray-600">
                    <li>• 10EMA above 20EMA (strong trend)</li>
                    <li>• Recent big move (≥6% gain)</li>
                    <li>• Consolidation with volume dry-up</li>
                    <li>• Clear pivot level to watch</li>
                  </ul>
                  <p className="text-sm text-gray-500 mt-4">
                    This pattern is specific and may not always find matches.
                  </p>
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {picks.map((pick: any, index: number) => {
                  const isBreakoutReady = pick.status === 'breakout_ready'
                  const isMonitoring = pick.status === 'monitoring'
                  
                  return (
                    <Card 
                      key={pick.id} 
                      className={`border-2 transition-colors ${
                        isBreakoutReady 
                          ? 'border-green-500 bg-green-50' 
                          : 'border-gray-200 hover:border-blue-300'
                      }`}
                    >
                      <CardHeader>
                        <div className="flex justify-between items-start mb-2">
                          <div>
                            <CardTitle className="text-xl">{pick.ticker}</CardTitle>
                            <CardDescription>Rank #{pick.rank}</CardDescription>
                          </div>
                          <Badge className={isBreakoutReady ? 'bg-green-600' : 'bg-blue-600'}>
                            Pivot: ${pick.pivot_price}
                          </Badge>
                        </div>
                        <Badge 
                          variant="outline" 
                          className={
                            isBreakoutReady 
                              ? 'bg-green-100 text-green-800 border-green-300' 
                              : 'bg-blue-100 text-blue-800 border-blue-300'
                          }
                        >
                          {isBreakoutReady ? '🎯 READY TO BUY!' : '⏳ Monitoring'}
                        </Badge>
                      </CardHeader>
                      <CardContent>
                        <div className="space-y-2 text-sm">
                          <div>
                            <span className="text-gray-500">Current:</span>{' '}
                            <span className="font-medium">${pick.current_price || 'N/A'}</span>
                          </div>
                          <div>
                            <span className="text-gray-500">Distance to Pivot:</span>{' '}
                            <span className="font-medium">{pick.distance_to_pivot}%</span>
                          </div>
                          {isBreakoutReady && pick.breakout_volume_multiplier && (
                            <div className="pt-2 border-t">
                              <span className="text-green-700 font-semibold">
                                Volume: {pick.breakout_volume_multiplier}x average
                              </span>
                            </div>
                          )}
                          <div className="pt-2">
                            <Button 
                              size="sm" 
                              className={`w-full ${
                                isBreakoutReady 
                                  ? 'bg-green-600 hover:bg-green-700' 
                                  : 'bg-gray-600 hover:bg-gray-700'
                              }`}
                            >
                              {isBreakoutReady ? 'Enter Position' : 'View Details'}
                            </Button>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  )
                })}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Open Positions Section */}
        <Card>
          <CardHeader>
            <CardTitle>Open Positions</CardTitle>
            <CardDescription>
              Your active option positions with daily rule monitoring
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-12 text-gray-500">
              <p>No open positions</p>
              <p className="text-sm mt-2">
                Enter a position when one of your Top-3 picks breaks out on volume
              </p>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  )
}

