import streamlit as st
import requests
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import time
import json
from datetime import datetime, timedelta
import os


# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Page configuration
st.set_page_config(
    page_title="🛡️ AI Content Moderation System",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better UI
st.markdown("""
<style>
.metric-card {
    background-color: #f0f2f6;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 5px solid #1f77b4;
}

.success-card {
    background-color: #d4edda;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 5px solid #28a745;
}

.warning-card {
    background-color: #fff3cd;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 5px solid #ffc107;
}

.danger-card {
    background-color: #f8d7da;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 5px solid #dc3545;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 2rem;
}
</style>
""", unsafe_allow_html=True)

# Helper functions
@st.cache_data(ttl=5)
def fetch_dashboard_data():
    """Fetch dashboard data from backend"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/analytics/dashboard")
        if response.status_code == 200:
            return response.json()["data"]
        return None
    except Exception as e:
        st.error(f"Error fetching dashboard data: {e}")
        return None

@st.cache_data(ttl=30)
def fetch_metric_history(metric_name, hours=24):
    """Fetch historical metric data"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/analytics/metrics/{metric_name}?hours={hours}")
        if response.status_code == 200:
            return response.json()["data"]
        return None
    except Exception as e:
        st.error(f"Error fetching metric history: {e}")
        return None

def submit_content(text, user_id, content_type="text"):
    """Submit content for moderation"""
    try:
        response = requests.post(f"{BACKEND_URL}/api/content/submit", json={
            "text": text,
            "user_id": user_id,
            "content_type": content_type,
            "source": "dashboard"
        })
        return response.json()
    except Exception as e:
        st.error(f"Error submitting content: {e}")
        return None

def generate_demo_content(scenario, parameters=None):
    """Generate demo content"""
    try:
        response = requests.post(f"{BACKEND_URL}/api/demo/generate", json={
            "scenario": scenario,
            "parameters": parameters or {}
        })
        return response.json()
    except Exception as e:
        st.error(f"Error generating demo content: {e}")
        return None

def reset_demo_data():
    """Reset demo data"""
    try:
        response = requests.post(f"{BACKEND_URL}/api/demo/reset")
        return response.json()
    except Exception as e:
        st.error(f"Error resetting demo data: {e}")
        return None

def get_user_reputation(user_id):
    """Get user reputation"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/user/{user_id}/reputation")
        if response.status_code == 200:
            return response.json()["data"]
        return None
    except Exception as e:
        st.error(f"Error fetching user reputation: {e}")
        return None

# Main dashboard
def main():
    # Title and header
    st.title("🛡️ AI Content Moderation System")
    st.markdown("Real-time content moderation using Redis + AI")

    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox("Choose a page", [
        "📊 Live Dashboard",
        "👥 User Management", 
        "🔍 Content Review",
        "⚙️ System Settings",
        "🎮 Demo Mode"
    ])

    # Main content based on selected page
    if page == "📊 Live Dashboard":
        show_live_dashboard()
    elif page == "👥 User Management":
        show_user_management()
    elif page == "🔍 Content Review":
        show_content_review()
    elif page == "⚙️ System Settings":
        show_system_settings()
    elif page == "🎮 Demo Mode":
        show_demo_mode()

def show_live_dashboard():
    """Display live dashboard with metrics and charts"""
    st.header("📊 Live Dashboard")
    
    # Fetch dashboard data
    dashboard_data = fetch_dashboard_data()
    
    if not dashboard_data:
        st.error("Unable to fetch dashboard data. Please check if the backend is running.")
        return
    
    # Top metrics row
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Content Processed", dashboard_data["metrics"].get("content_processed", 0))
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="success-card">', unsafe_allow_html=True)
        st.metric("Approved", dashboard_data["metrics"].get("decision_approved", 0))
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col3:
        st.markdown('<div class="warning-card">', unsafe_allow_html=True)
        st.metric("Flagged", dashboard_data["metrics"].get("decision_flagged", 0))
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col4:
        st.markdown('<div class="danger-card">', unsafe_allow_html=True)
        st.metric("Blocked", dashboard_data["metrics"].get("decision_blocked", 0))
        st.markdown('</div>', unsafe_allow_html=True)

    # System health and processing stats
    st.subheader("🏥 System Health")
    col1, col2 = st.columns(2)
    
    with col1:
        system_health = dashboard_data["system_health"]
        if system_health["connected"]:
            st.success(f"✅ Redis Connected - {system_health.get('redis_version', 'Unknown version')}")
            st.info(f"Memory Usage: {system_health.get('used_memory', 'Unknown')}")
        else:
            st.error("❌ Redis Disconnected")
    
    with col2:
        processing_stats = dashboard_data["processing_stats"]
        st.info(f"Queue Length: {processing_stats.get('stream_length', 0)}")
        st.info(f"Processed Last Hour: {processing_stats.get('processed_last_hour', 0)}")

    # Charts section
    st.subheader("📈 Analytics Charts")
    
    tab1, tab2, tab3 = st.tabs(["Content Volume", "Decision Breakdown", "Processing Times"])
    
    with tab1:
        # Content volume over time
        metric_data = fetch_metric_history("content_submitted", 24)
        if metric_data and metric_data["data_points"]:
            df = pd.DataFrame(metric_data["data_points"])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            fig = px.line(df, x='timestamp', y='value', 
                         title='Content Submissions Over Time',
                         labels={'value': 'Count', 'timestamp': 'Time'})
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No content volume data available yet")
    
    with tab2:
        # Decision breakdown pie chart
        metrics = dashboard_data["metrics"]
        decisions = {
            "Approved": metrics.get("decision_approved", 0),
            "Flagged": metrics.get("decision_flagged", 0), 
            "Blocked": metrics.get("decision_blocked", 0)
        }
        
        if sum(decisions.values()) > 0:
            fig = px.pie(values=list(decisions.values()), names=list(decisions.keys()),
                        title="Moderation Decisions Distribution")
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No decision data available yet")
    
    with tab3:
        # Processing times (placeholder - would need actual metric)
        st.info("Processing time metrics will be available after content is processed")

    # User reputation leaderboard
    st.subheader("🏆 User Reputation Leaderboard")
    leaderboard = dashboard_data.get("leaderboard", [])
    
    if leaderboard:
        df = pd.DataFrame(leaderboard)
        df.index = df.index + 1  # Start from 1
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No reputation data available yet")

    # Auto-refresh button
    if st.button("🔄 Refresh Dashboard"):
        st.cache_data.clear()
        st.rerun()

def show_user_management():
    """Display user management interface"""
    st.header("👥 User Management")
    
    # User lookup section
    st.subheader("🔍 User Lookup")
    user_id = st.text_input("Enter User ID:", placeholder="e.g., alice_trusted")
    
    if user_id and st.button("Get User Info"):
        user_data = get_user_reputation(user_id)
        if user_data:
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("Current Reputation", user_data["current_score"])
                
                # Determine user tier
                score = user_data["current_score"]
                if score >= 900:
                    tier = "🌟 Trusted User"
                    color = "success"
                elif score >= 500:
                    tier = "👤 Normal User"
                    color = "info"
                elif score >= 200:
                    tier = "👁️ Watched User"
                    color = "warning"
                else:
                    tier = "⚠️ Restricted User"
                    color = "error"
                
                if color == "success":
                    st.success(tier)
                elif color == "info":
                    st.info(tier)
                elif color == "warning":
                    st.warning(tier)
                else:
                    st.error(tier)
            
            with col2:
                violations = user_data.get("violations", [])
                st.metric("Total Violations", len(violations))
                
                if violations:
                    st.subheader("Recent Violations")
                    for violation in violations[:5]:  # Show last 5
                        v_data = json.loads(violation) if isinstance(violation, str) else violation
                        st.write(f"📅 {v_data.get('timestamp', 'Unknown')} - {v_data.get('points_change', 0)} points")
        else:
            st.error("User not found or error fetching data")

    # Demo users section
    st.subheader("🎭 Demo Users")
    demo_users = {
        "alice_trusted": "Trusted user with high reputation",
        "bob_normal": "Normal user with average reputation", 
        "charlie_risky": "Watched user with low reputation",
        "eve_bot": "Restricted user with very low reputation"
    }
    
    for user_id, description in demo_users.items():
        col1, col2, col3 = st.columns([2, 3, 1])
        with col1:
            st.write(f"**{user_id}**")
        with col2:
            st.write(description)
        with col3:
            if st.button("View", key=f"view_{user_id}"):
                user_data = get_user_reputation(user_id)
                if user_data:
                    st.session_state[f"user_data_{user_id}"] = user_data

    # Show user data if requested
    for user_id in demo_users.keys():
        if f"user_data_{user_id}" in st.session_state:
            data = st.session_state[f"user_data_{user_id}"]
            with st.expander(f"Details for {user_id}", expanded=True):
                st.json(data)

def show_content_review():
    """Display content submission and review interface"""
    st.header("🔍 Content Review")
    
    # Content submission section
    st.subheader("📝 Submit Content for Moderation")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        content_text = st.text_area("Content Text:", 
                                   placeholder="Enter text content to be moderated...",
                                   height=100)
    
    with col2:
        user_id = st.selectbox("User ID:", [
            "alice_trusted",
            "bob_normal", 
            "charlie_risky",
            "eve_bot",
            "custom"
        ])
        
        if user_id == "custom":
            user_id = st.text_input("Custom User ID:")
        
        content_type = st.selectbox("Content Type:", ["text", "image"])

    if st.button("🚀 Submit for Moderation") and content_text and user_id:
        with st.spinner("Submitting content..."):
            result = submit_content(content_text, user_id, content_type)
            
            if result and result.get("success"):
                st.success("✅ Content submitted successfully!")
                content_id = result["data"]["content_id"]
                st.info(f"Content ID: {content_id}")
                
                # Store for status checking
                st.session_state["last_content_id"] = content_id
            else:
                st.error("❌ Failed to submit content")

    # Content status checking
    st.subheader("📋 Check Content Status")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        content_id = st.text_input("Content ID:", 
                                  value=st.session_state.get("last_content_id", ""),
                                  placeholder="Enter content ID to check status").strip()
    
    with col2:
        st.write("")  # Spacing
        st.write("")  # Spacing
        check_status = st.button("Check Status")

    if check_status and content_id:
        try:
            # Clean and encode the content ID
            content_id = content_id.strip()
            if content_id:
                import urllib.parse
                encoded_content_id = urllib.parse.quote(content_id, safe='')
                response = requests.get(f"{BACKEND_URL}/api/content/{encoded_content_id}/status")
            if response.status_code == 200:
                status_data = response.json()["data"]
                
                st.subheader("📊 Content Status")
                
                # Status display
                status = status_data.get("status", "unknown")
                if status == "approved":
                    st.success(f"✅ Status: {status.upper()}")
                elif status == "flagged":
                    st.warning(f"⚠️ Status: {status.upper()}")
                elif status == "blocked":
                    st.error(f"❌ Status: {status.upper()}")
                else:
                    st.info(f"ℹ️ Status: {status.upper()}")
                
                # Display details
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Submitted:** {status_data.get('submitted_at', 'Unknown')}")
                    st.write(f"**Processed:** {status_data.get('processed_at', 'Not yet processed')}")
                
                with col2:
                    processing_time = status_data.get('processing_time')
                    if processing_time:
                        st.write(f"**Processing Time:** {processing_time:.3f}s")
                
                # Show decision details if available
                final_decision = status_data.get("final_decision")
                if final_decision:
                    st.subheader("🤖 AI Analysis Results")
                    st.write(f"**Confidence:** {final_decision.get('confidence', 0):.2f}")
                    
                    reasons = final_decision.get("reasons", [])
                    if reasons:
                        st.write("**Reasons:**")
                        for reason in reasons:
                            st.write(f"- {reason}")
            else:
                st.error("Content not found or error fetching status")
                
        except Exception as e:
            st.error(f"Error checking status: {e}")

def show_system_settings():
    """Display system settings and configuration"""
    st.header("⚙️ System Settings")
    
    # System information
    st.subheader("ℹ️ System Information")
    
    try:
        response = requests.get(f"{BACKEND_URL}/health")
        if response.status_code == 200:
            health_data = response.json()
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("System Status", 
                         "🟢 Healthy" if health_data["status"] == "healthy" else "🔴 Unhealthy")
                st.metric("AI Models Loaded", health_data.get("ai_models_loaded", 0))
            
            with col2:
                redis_info = health_data.get("redis", {})
                st.metric("Redis Status", 
                         "🟢 Connected" if redis_info.get("connected") else "🔴 Disconnected")
                st.write(f"**Redis Version:** {redis_info.get('redis_version', 'Unknown')}")
                st.write(f"**Memory Usage:** {redis_info.get('used_memory', 'Unknown')}")
        else:
            st.error("Unable to fetch system health information")
    
    except Exception as e:
        st.error(f"Error fetching system info: {e}")

    # Configuration settings (placeholder)
    st.subheader("🔧 Configuration")
    st.info("Configuration settings will be available in future versions")
    
    # Backend URL setting
    st.subheader("🔗 Backend Connection")
    current_backend = st.text_input("Backend URL:", value=BACKEND_URL)
    if st.button("Test Connection"):
        try:
            response = requests.get(f"{current_backend}/health", timeout=5)
            if response.status_code == 200:
                st.success("✅ Connection successful!")
            else:
                st.error(f"❌ Connection failed: {response.status_code}")
        except Exception as e:
            st.error(f"❌ Connection failed: {e}")

def show_demo_mode():
    """Display demo mode with various scenarios"""
    st.header("🎮 Demo Mode")
    st.markdown("Test the system with various scenarios and pre-built content")
    
    # Demo scenario selection
    st.subheader("🎯 Demo Scenarios")
    
    scenario_tabs = st.tabs([
        "🧪 Individual Content", 
        "⚡ Spam Attack", 
        "👥 User Behavior",
        "🏃 Performance Test"
    ])
    
    with scenario_tabs[0]:
        st.subheader("🧪 Individual Content Moderation")
        st.markdown("Test individual pieces of content with different characteristics")
        
        content_categories = {
            "Clean Content": "Beautiful sunset today! Great weather for hiking.",
            "Toxic Content": "You're all stupid idiots and I hate everyone here",
            "Spam Content": "CLICK HERE FOR FREE MONEY!!! LIMITED TIME!!!",
            "Borderline Content": "This policy is really frustrating and annoying"
        }
        
        selected_category = st.selectbox("Choose content type:", list(content_categories.keys()))
        content_text = st.text_area("Content:", value=content_categories[selected_category])
        user_id = st.selectbox("User:", ["alice_trusted", "bob_normal", "charlie_risky", "eve_bot"])
        
        if st.button("🧪 Test This Content"):
            with st.spinner("Processing..."):
                result = submit_content(content_text, user_id)
                if result and result.get("success"):
                    st.success("Content submitted! Check the Live Dashboard for results.")
                    st.json(result)
    
    with scenario_tabs[1]:
        st.subheader("⚡ Coordinated Spam Attack Simulation")
        st.markdown("Simulate a coordinated attack with multiple similar spam messages")
        
        attack_size = st.slider("Attack Size (number of messages):", 5, 50, 20)
        
        if st.button("🚨 Simulate Spam Attack"):
            with st.spinner("Generating spam attack..."):
                result = generate_demo_content("spam_attack", {"size": attack_size})
                if result and result.get("success"):
                    st.success(f"✅ Generated {attack_size} spam messages!")
                    st.info("Check the Live Dashboard to see the coordinated attack detection in action")
                    st.json(result)
                else:
                    st.error("Failed to generate spam attack")
    
    with scenario_tabs[2]:
        st.subheader("👥 User Behavior Simulation")
        st.markdown("Simulate realistic user posting behavior")
        
        col1, col2 = st.columns(2)
        
        with col1:
            user_id = st.selectbox("Select User:", [
                "alice_trusted",
                "bob_normal", 
                "charlie_risky",
                "eve_bot"
            ])
        
        with col2:
            content_count = st.slider("Number of posts:", 5, 20, 10)
        
        if st.button("👤 Simulate User Behavior"):
            with st.spinner("Simulating user behavior..."):
                result = generate_demo_content("user_behavior", {
                    "user_id": user_id,
                    "count": content_count
                })
                if result and result.get("success"):
                    st.success(f"✅ Generated {content_count} posts for {user_id}")
                    st.json(result)
                else:
                    st.error("Failed to simulate user behavior")
    
    with scenario_tabs[3]:
        st.subheader("🏃 Performance Testing")
        st.markdown("Test system performance with high volume content")
        
        test_size = st.slider("Number of content items:", 100, 2000, 1000)
        st.warning(f"This will generate {test_size} content items for processing")
        
        if st.button("🚀 Start Performance Test"):
            with st.spinner("Generating performance test data..."):
                result = generate_demo_content("performance_test", {"count": test_size})
                if result and result.get("success"):
                    st.success(f"✅ Generated {test_size} items for performance testing!")
                    st.info("Monitor the Live Dashboard to see processing performance")
                    st.json(result)
                else:
                    st.error("Failed to generate performance test data")

    # Demo data management
    st.subheader("🔄 Demo Data Management")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🗑️ Reset Demo Data"):
            with st.spinner("Resetting demo data..."):
                result = reset_demo_data()
                if result and result.get("success"):
                    st.success("✅ Demo data reset successfully!")
                    st.cache_data.clear()
                else:
                    st.error("Failed to reset demo data")
    
    with col2:
        if st.button("📊 Get Demo Stats"):
            try:
                response = requests.get(f"{BACKEND_URL}/api/demo/stats")
                if response.status_code == 200:
                    stats = response.json()["data"]
                    st.json(stats)
                else:
                    st.error("Failed to fetch demo stats")
            except Exception as e:
                st.error(f"Error fetching stats: {e}")

# Auto-refresh for live data
if "auto_refresh" not in st.session_state:
    st.session_state.auto_refresh = False

# Footer
st.markdown("---")
st.markdown("🛡️ **AI Content Moderation System** | Built with Redis + FastAPI + Streamlit")

if __name__ == "__main__":
    main()
