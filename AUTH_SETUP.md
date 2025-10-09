# Authentication Setup Guide

SlipStream now has full authentication implemented using Supabase Auth! 🎉

## What's Been Implemented

### Backend
- ✅ JWT token verification middleware (`backend/auth/middleware.py`)
- ✅ `@require_auth` decorator for protected routes
- ✅ Auth endpoints for profile management (`/api/auth/profile`, `/api/auth/setup`)
- ✅ Protected screening endpoints (requires authentication)
- ✅ User profile creation on signup

### Frontend
- ✅ Login page (`/login`)
- ✅ Signup page (`/signup`)
- ✅ Protected route wrapper for dashboard
- ✅ Automatic token management in API client
- ✅ Logout functionality
- ✅ Session persistence

## Setup Instructions

### 1. Get Your Supabase JWT Secret

1. Go to your Supabase project dashboard
2. Navigate to **Settings** → **API**
3. Scroll down to **JWT Settings**
4. Copy the **JWT Secret** (it's a long string starting with something like `your-super-secret-jwt-token-with-at-least-32-characters-long`)

### 2. Update Backend Environment Variables

Add to your `backend/.env`:

```bash
# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_JWT_SECRET=your-jwt-secret-from-step-1
```

### 3. Install New Backend Dependencies

```bash
cd backend
pip install PyJWT==2.8.0
```

### 4. Restart Your Backend

```bash
cd backend
python run.py
```

### 5. Test the Authentication Flow

1. **Start the frontend** (if not already running):
   ```bash
   cd frontend
   npm run dev
   ```

2. **Visit** `http://localhost:3000`

3. **Click "Get Started"** to create an account

4. **Sign up** with your email and password
   - The system will automatically:
     - Create your user profile
     - Activate the default "EMA Swing Breakout" recipe
     - Log you in and redirect to the dashboard

5. **Dashboard is now protected!**
   - You'll be automatically redirected to `/login` if not authenticated
   - Your session persists across page refreshes
   - Click "Logout" to sign out

## How It Works

### Authentication Flow

```
┌─────────────┐
│   Signup    │
│  /signup    │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────┐
│  Supabase Auth                  │
│  - Creates user                 │
│  - Returns JWT token            │
└──────┬──────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│  Backend /api/auth/setup        │
│  - Creates user_profile         │
│  - Activates default recipe     │
└──────┬──────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│  Dashboard                      │
│  - Protected by ProtectedRoute  │
│  - Token sent with all requests │
└─────────────────────────────────┘
```

### Token Management

- **Frontend**: Automatically fetches the current session token from Supabase and includes it in the `Authorization` header for all API requests
- **Backend**: Verifies the JWT token using the `@require_auth` decorator, extracts the user ID, and makes it available as `request.user_id`

### Protected Routes

#### Backend (Flask)
```python
from auth.middleware import require_auth

@bp.route('/api/screening/latest', methods=['GET'])
@require_auth
def get_latest_picks():
    user_id = request.user_id  # Automatically available after @require_auth
    # ... rest of the code
```

#### Frontend (Next.js)
```tsx
export default function Dashboard() {
  return (
    <ProtectedRoute>
      <DashboardContent />
    </ProtectedRoute>
  )
}
```

## Testing

### Test Login
1. Visit `http://localhost:3000/login`
2. Enter your credentials
3. You should be redirected to the dashboard

### Test Protected API
```bash
# Without token (should fail)
curl http://localhost:5001/api/screening/latest

# Response: {"error": "No authorization header", "success": false}

# With token (should succeed)
curl -H "Authorization: Bearer YOUR_JWT_TOKEN" http://localhost:5001/api/screening/latest
```

### Test Logout
1. Click the "Logout" button in the dashboard header
2. You should be redirected to `/login`
3. Trying to access `/dashboard` should redirect you back to `/login`

## User Profile & Recipe Activation

When a user signs up, the backend automatically:

1. **Creates a user profile** in the `user_profiles` table with:
   - `user_id` (from Supabase Auth)
   - `email`
   - Default notification preferences

2. **Activates the default recipe** by creating a record in `user_recipes`:
   - Links the user to the "EMA Swing Breakout" recipe
   - Sets it as active

This ensures that new users can immediately start using the screening functionality!

## Troubleshooting

### "Invalid or expired token"
- Make sure `SUPABASE_JWT_SECRET` is correctly set in your backend `.env`
- The secret must match exactly what's in your Supabase project settings

### "No active recipe found"
- Run the signup flow again, or manually insert a record into `user_recipes`:
  ```sql
  INSERT INTO user_recipes (user_id, recipe_id, is_active)
  VALUES ('your-user-id', 'recipe-id-from-recipes-table', true);
  ```

### Dashboard shows "Loading..." forever
- Check browser console for errors
- Make sure Supabase URL and Anon Key are correct in `frontend/.env.local`
- Verify the backend is running on port 5001

## Next Steps

Now that authentication is working, you can:

1. ✅ Run the AI-powered screening (it will save picks for your user)
2. ✅ View your personalized Top-3 picks
3. 🚧 Build position management (enter/exit trades)
4. 🚧 Set up daily monitoring notifications
5. 🚧 Deploy to production on Vercel

## Security Notes

- **JWT Secret**: Keep this secret! Never commit it to version control
- **HTTPS**: In production, always use HTTPS for all API calls
- **Token Expiry**: Supabase tokens expire after 1 hour by default. The frontend automatically refreshes them.
- **Row-Level Security**: The database has RLS policies to ensure users can only access their own data

---

**Authentication is now live!** 🎉 Users can sign up, log in, and access their personalized trading dashboard.
