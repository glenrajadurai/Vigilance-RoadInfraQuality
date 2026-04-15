from django.shortcuts import render
from pymongo import MongoClient
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import io
import urllib, base64

matplotlib.use('Agg') 

def dashboard(request):
    client = MongoClient('mongodb://localhost:27017/')
    db = client['RoadSafety'] 
    collection = db['accidents']

    # Filters
    selected_city = request.GET.get('city', 'All')
    selected_weather = request.GET.get('weather', 'All')
    selected_severity = request.GET.get('severity', 'All')

    query = {}
    if selected_city != 'All': query['city'] = {'$regex': f".*{selected_city}.*", '$options': 'i'}
    if selected_weather != 'All': query['weather'] = {'$regex': f".*{selected_weather}.*", '$options': 'i'}
    if selected_severity != 'All': query['accident_severity'] = {'$regex': f".*{selected_severity}.*", '$options': 'i'}

    data = list(collection.find(query))
    df = pd.DataFrame(data) if data else pd.DataFrame()
    
    # Fallback to sample if empty
    if df.empty:
        df = pd.DataFrame(list(collection.find().limit(300)))
        total_display = "SAMPLE DATA"
    else:
        total_display = len(df)

    # --- STYLE SETTINGS FOR ALL GRAPHS ---
    plt.rcParams.update({'font.size': 12, 'axes.labelweight': 'bold', 'figure.facecolor': 'white'})

    # --- GRAPH 1: SEVERITY (Bar) ---
    graph1 = ""
    col_sev = next((c for c in ['accident_severity', 'severity'] if c in df.columns), None)
    if not df.empty and col_sev:
        plt.figure(figsize=(6, 4))
        counts = df[col_sev].value_counts()
        bars = plt.bar(counts.index, counts.values, color=['#7f1d1d', '#dc2626', '#f87171'], edgecolor='black', linewidth=1)
        
        # Add numeric labels on top of bars
        for bar in bars:
            yval = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2, yval + 1, int(yval), ha='center', va='bottom', fontweight='bold', fontsize=11)

        plt.title('INCIDENT SEVERITY COUNT', fontsize=14, fontweight='bold', pad=15)
        plt.ylabel('Number of Incidents', fontsize=11)
        plt.grid(axis='y', linestyle='--', alpha=0.4)
        plt.tight_layout()
        
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        graph1 = base64.b64encode(buf.read()).decode('utf-8')
        plt.close()

    # --- GRAPH 2: INFRASTRUCTURE (Pie Chart) ---
    graph2 = ""
    col_road = next((c for c in ['road_type', 'infrastructure'] if c in df.columns), None)
    if not df.empty and col_road:
        plt.figure(figsize=(6, 4))
        counts = df[col_road].value_counts()
        
        # Standard Pie Chart (Removed the white centre_circle)
        plt.pie(
            counts, 
            labels=counts.index, 
            autopct='%1.1f%%', 
            colors=['#991b1b', '#ea580c', '#fbbf24', '#7c2d12'], 
            startangle=140, 
            pctdistance=0.85, # Moves percentages slightly outward for better legibility
            textprops={'fontweight': 'bold', 'fontsize': 11}
        )
        
        plt.title('INFRASTRUCTURE IMPACT', fontsize=14, fontweight='bold', pad=15)
        plt.tight_layout()
        
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        graph2 = base64.b64encode(buf.read()).decode('utf-8')
        plt.close()

    return render(request, 'dashboard.html', {
        'graph1': graph1, 'graph2': graph2,
        'total_accidents': total_display,
        'selected_city': selected_city, 'selected_weather': selected_weather,
        'selected_severity': selected_severity,
    })