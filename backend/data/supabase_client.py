"""
Supabase client for database operations
"""

import os
from supabase import create_client, Client
from typing import Optional, Dict, List, Any
from datetime import datetime, date

class SupabaseClient:
    """Wrapper for Supabase operations"""
    
    def __init__(self):
        url = os.getenv('SUPABASE_URL')
        key = os.getenv('SUPABASE_SERVICE_KEY')
        
        if not url or not key:
            raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set")
        
        self.client: Client = create_client(url, key)
    
    # ==================== RECIPES ====================
    
    def get_all_recipes(self, active_only: bool = True) -> List[Dict]:
        """Get all recipes"""
        query = self.client.table('recipes').select('*')
        if active_only:
            query = query.eq('is_active', True)
        response = query.execute()
        return response.data
    
    def get_recipe_by_id(self, recipe_id: str) -> Optional[Dict]:
        """Get recipe by ID"""
        response = self.client.table('recipes').select('*').eq('id', recipe_id).execute()
        return response.data[0] if response.data else None
    
    def get_recipe_by_name(self, name: str) -> Optional[Dict]:
        """Get recipe by name"""
        response = self.client.table('recipes').select('*').eq('name', name).execute()
        return response.data[0] if response.data else None
    
    # ==================== USER PROFILES ====================
    
    def get_user_profile(self, user_id: str) -> Optional[Dict]:
        """Get user profile"""
        response = self.client.table('user_profiles').select('*').eq('id', user_id).execute()
        return response.data[0] if response.data else None
    
    def create_user_profile(self, user_id: str, email: str, preferences: Optional[Dict] = None) -> Dict:
        """Create user profile"""
        data = {
            'id': user_id,
            'email': email,
            'notification_email': email
        }
        if preferences:
            data['preferences'] = preferences
        
        response = self.client.table('user_profiles').insert(data).execute()
        return response.data[0]
    
    def update_user_profile(self, user_id: str, updates: Dict) -> Dict:
        """Update user profile"""
        response = self.client.table('user_profiles').update(updates).eq('id', user_id).execute()
        return response.data[0]
    
    # ==================== USER RECIPES ====================
    
    def get_active_recipe(self, user_id: str) -> Optional[Dict]:
        """Get user's active recipe"""
        response = (
            self.client.table('user_recipes')
            .select('*, recipes(*)')
            .eq('user_id', user_id)
            .eq('active', True)
            .execute()
        )
        return response.data[0] if response.data else None
    
    def set_active_recipe(self, user_id: str, recipe_id: str) -> Dict:
        """Set user's active recipe (deactivates others)"""
        # Deactivate all current recipes
        self.client.table('user_recipes').update({'active': False}).eq('user_id', user_id).execute()
        
        # Check if user_recipe exists
        existing = (
            self.client.table('user_recipes')
            .select('*')
            .eq('user_id', user_id)
            .eq('recipe_id', recipe_id)
            .execute()
        )
        
        if existing.data:
            # Update existing
            response = (
                self.client.table('user_recipes')
                .update({'active': True, 'activated_at': datetime.utcnow().isoformat()})
                .eq('user_id', user_id)
                .eq('recipe_id', recipe_id)
                .execute()
            )
        else:
            # Insert new
            response = self.client.table('user_recipes').insert({
                'user_id': user_id,
                'recipe_id': recipe_id,
                'active': True
            }).execute()
        
        return response.data[0]
    
    # ==================== PICKS ====================
    
    def get_latest_picks(self, recipe_id: str, limit: int = 3) -> List[Dict]:
        """Get latest picks for a recipe"""
        response = (
            self.client.table('picks')
            .select('*')
            .eq('recipe_id', recipe_id)
            .order('pick_date', desc=True)
            .order('rank', desc=False)
            .limit(limit)
            .execute()
        )
        return response.data
    
    def get_picks_by_date(self, recipe_id: str, pick_date: date) -> List[Dict]:
        """Get picks for a specific date"""
        response = (
            self.client.table('picks')
            .select('*')
            .eq('recipe_id', recipe_id)
            .eq('pick_date', pick_date.isoformat())
            .order('rank', desc=False)
            .execute()
        )
        return response.data
    
    def create_picks(self, picks: List[Dict]) -> List[Dict]:
        """Create multiple picks"""
        response = self.client.table('picks').insert(picks).execute()
        return response.data
    
    def update_pick(self, pick_id: str, updates: Dict) -> Dict:
        """Update a pick"""
        response = self.client.table('picks').update(updates).eq('id', pick_id).execute()
        return response.data[0]
    
    def get_picks_by_status(self, recipe_id: str, status: str) -> List[Dict]:
        """Get picks by status (monitoring, breakout_ready, entered, etc.)"""
        response = (
            self.client.table('picks')
            .select('*')
            .eq('recipe_id', recipe_id)
            .eq('status', status)
            .order('pick_date', desc=True)
            .order('rank', desc=False)
            .execute()
        )
        return response.data
    
    def mark_pick_breakout_ready(
        self,
        pick_id: str,
        breakout_date: date,
        breakout_price: float,
        breakout_volume: int,
        volume_multiplier: float
    ) -> Dict:
        """Mark a pick as breakout ready"""
        updates = {
            'status': 'breakout_ready',
            'breakout_date': breakout_date.isoformat(),
            'breakout_price': breakout_price,
            'breakout_volume': breakout_volume,
            'breakout_volume_multiplier': volume_multiplier,
            'last_checked_at': datetime.utcnow().isoformat(),
            'status_notes': f'Breakout detected: Volume {volume_multiplier:.1f}x average'
        }
        return self.update_pick(pick_id, updates)
    
    def mark_pick_entered(self, pick_id: str, position_id: str) -> Dict:
        """Mark a pick as entered (when user creates position)"""
        updates = {
            'status': 'entered',
            'status_notes': f'Position opened: {position_id}'
        }
        return self.update_pick(pick_id, updates)
    
    def mark_pick_missed(self, pick_id: str, reason: str = 'Consolidation failed or opportunity missed') -> Dict:
        """Mark a pick as missed"""
        updates = {
            'status': 'missed',
            'status_notes': reason
        }
        return self.update_pick(pick_id, updates)
    
    # ==================== WATCHLIST CHECKS ====================
    
    def get_watchlist_checks(self, pick_id: str, limit: Optional[int] = None) -> List[Dict]:
        """Get watchlist checks for a pick"""
        query = (
            self.client.table('watchlist_checks')
            .select('*')
            .eq('pick_id', pick_id)
            .order('check_date', desc=True)
        )
        if limit:
            query = query.limit(limit)
        response = query.execute()
        return response.data
    
    def get_latest_watchlist_check(self, pick_id: str) -> Optional[Dict]:
        """Get latest watchlist check for a pick"""
        checks = self.get_watchlist_checks(pick_id, limit=1)
        return checks[0] if checks else None
    
    def create_watchlist_check(self, check_data: Dict) -> Dict:
        """Create a watchlist check"""
        response = self.client.table('watchlist_checks').insert(check_data).execute()
        return response.data[0]
    
    # ==================== POSITIONS ====================
    
    def get_user_positions(self, user_id: str, status: Optional[str] = None) -> List[Dict]:
        """Get user's positions"""
        query = self.client.table('positions').select('*').eq('user_id', user_id)
        if status:
            query = query.eq('status', status)
        response = query.order('entry_date', desc=True).execute()
        return response.data
    
    def get_position_by_id(self, position_id: str) -> Optional[Dict]:
        """Get position by ID"""
        response = self.client.table('positions').select('*').eq('id', position_id).execute()
        return response.data[0] if response.data else None
    
    def create_position(self, position_data: Dict) -> Dict:
        """Create a position"""
        response = self.client.table('positions').insert(position_data).execute()
        return response.data[0]
    
    def update_position(self, position_id: str, updates: Dict) -> Dict:
        """Update a position"""
        response = self.client.table('positions').update(updates).eq('id', position_id).execute()
        return response.data[0]
    
    def close_position(self, position_id: str, exit_data: Dict) -> Dict:
        """Close a position"""
        updates = {
            'status': 'closed',
            'exit_price': exit_data['exit_price'],
            'exit_date': exit_data.get('exit_date', datetime.utcnow().isoformat()),
            'exit_reason': exit_data.get('exit_reason', 'manual'),
            'exit_notes': exit_data.get('exit_notes'),
            'exit_underlying_price': exit_data.get('exit_underlying_price')
        }
        return self.update_position(position_id, updates)
    
    # ==================== DAILY CHECKS ====================
    
    def get_daily_checks(self, position_id: str, limit: Optional[int] = None) -> List[Dict]:
        """Get daily checks for a position"""
        query = (
            self.client.table('daily_checks')
            .select('*')
            .eq('position_id', position_id)
            .order('check_date', desc=True)
        )
        if limit:
            query = query.limit(limit)
        response = query.execute()
        return response.data
    
    def get_latest_daily_check(self, position_id: str) -> Optional[Dict]:
        """Get latest daily check for a position"""
        checks = self.get_daily_checks(position_id, limit=1)
        return checks[0] if checks else None
    
    def create_daily_check(self, check_data: Dict) -> Dict:
        """Create a daily check"""
        response = self.client.table('daily_checks').insert(check_data).execute()
        return response.data[0]
    
    # ==================== NOTIFICATIONS ====================
    
    def get_user_notifications(self, user_id: str, limit: Optional[int] = None, unread_only: bool = False) -> List[Dict]:
        """Get user's notifications"""
        query = self.client.table('notifications').select('*').eq('user_id', user_id)
        if unread_only:
            query = query.is_('read_at', 'null')
        query = query.order('created_at', desc=True)
        if limit:
            query = query.limit(limit)
        response = query.execute()
        return response.data
    
    def create_notification(self, notification_data: Dict) -> Dict:
        """Create a notification"""
        response = self.client.table('notifications').insert(notification_data).execute()
        return response.data[0]
    
    def mark_notification_read(self, notification_id: str) -> Dict:
        """Mark notification as read"""
        response = (
            self.client.table('notifications')
            .update({'read_at': datetime.utcnow().isoformat()})
            .eq('id', notification_id)
            .execute()
        )
        return response.data[0]
    
    # ==================== MONTHLY REPORTS ====================
    
    def get_monthly_reports(self, user_id: str, recipe_id: Optional[str] = None) -> List[Dict]:
        """Get user's monthly reports"""
        query = self.client.table('monthly_reports').select('*').eq('user_id', user_id)
        if recipe_id:
            query = query.eq('recipe_id', recipe_id)
        response = query.order('year', desc=True).order('month', desc=True).execute()
        return response.data
    
    def get_monthly_report(self, user_id: str, recipe_id: str, year: int, month: int) -> Optional[Dict]:
        """Get specific monthly report"""
        response = (
            self.client.table('monthly_reports')
            .select('*')
            .eq('user_id', user_id)
            .eq('recipe_id', recipe_id)
            .eq('year', year)
            .eq('month', month)
            .execute()
        )
        return response.data[0] if response.data else None
    
    def create_or_update_monthly_report(self, report_data: Dict) -> Dict:
        """Create or update monthly report"""
        existing = self.get_monthly_report(
            report_data['user_id'],
            report_data['recipe_id'],
            report_data['year'],
            report_data['month']
        )
        
        if existing:
            response = (
                self.client.table('monthly_reports')
                .update(report_data)
                .eq('id', existing['id'])
                .execute()
            )
        else:
            response = self.client.table('monthly_reports').insert(report_data).execute()
        
        return response.data[0]


# Singleton instance
_client = None

def get_supabase_client() -> SupabaseClient:
    """Get or create Supabase client instance"""
    global _client
    if _client is None:
        _client = SupabaseClient()
    return _client
