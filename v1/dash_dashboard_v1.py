import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import pandas as pd
import plotly.express as px
from statsmodels.tsa.arima.model import ARIMA

# Load dataset
df = pd.read_csv(r"C:\Users\USER\Desktop\PortfolioProject1\QVI_transaction_data.csv")

# Preprocess data
df['DATE'] = pd.to_datetime(df['DATE'])
df['MONTH'] = df['DATE'].dt.to_period('M')
df['WEEK'] = df['DATE'].dt.isocalendar().week
df['UNIT_PRICE'] = df['TOT_SALES'] / df['PROD_QTY']

# Aggregate data for visuals
segment_sales = df.groupby("Segment")["TOT_SALES"].sum().reset_index()
txn_per_customer = df.groupby("LYLTY_CARD_NBR")["TXN_ID"].nunique().reset_index(name="Txn Count")
top_products = df.groupby("PROD_NAME")[["TOT_SALES", "PROD_QTY"]].sum().sort_values("TOT_SALES", ascending=False).head(10).reset_index()
monthly_sales = df.groupby(df['DATE'].dt.to_period('M'))['TOT_SALES'].sum().reset_index()

# Convert Period to datetime for monthly_sales
monthly_sales['DATE'] = monthly_sales['DATE'].dt.to_timestamp()

# Initialize Dash app
app = dash.Dash(__name__)
app.title = "Customer & Sales Behavior Dashboard"

# Layout
app.layout = html.Div([
    html.H1("Customer & Sales Behavior Dashboard", style={'textAlign': 'center'}),
    
    # Key Metrics Cards
    html.Div([
        html.Div([
            html.H4("Total Sales"),
            html.P(f"${df['TOT_SALES'].sum():,.2f}")
        ], style={'width': '24%', 'display': 'inline-block', 'textAlign': 'center'}),
        
        html.Div([
            html.H4("Total Transactions"),
            html.P(f"{df['TXN_ID'].nunique():,}")
        ], style={'width': '24%', 'display': 'inline-block', 'textAlign': 'center'}),
        
        html.Div([
            html.H4("Unique Customers"),
            html.P(f"{df['LYLTY_CARD_NBR'].nunique():,}")
        ], style={'width': '24%', 'display': 'inline-block', 'textAlign': 'center'}),
        
        html.Div([
            html.H4("Unique Products"),
            html.P(f"{df['PROD_NAME'].nunique():,}")
        ], style={'width': '24%', 'display': 'inline-block', 'textAlign': 'center'}),
    ], style={'margin': '20px 0'}),
    
    # Dropdown for filtering
    html.Div([
        html.Label("Select Segment:"),
        dcc.Dropdown(
            id='segment-filter',
            options=[{'label': seg, 'value': seg} for seg in segment_sales['Segment']],
            value=None,
            placeholder="All Segments",
            multi=False
        )
    ], style={'width': '50%', 'margin': 'auto'}),
    
    # Visuals
    html.Div([
        dcc.Graph(id='segment-sales-bar'),
        dcc.Graph(id='txn-histogram'),
        dcc.Graph(id='top-products-bar'),
        dcc.Graph(id='monthly-sales-line'),
        dcc.Graph(id='packet-size-preference'),
        dcc.Graph(id='unit-price-quantity-heatmap'),
        dcc.Graph(id='forecast-sales-line')
    ])
])

# Callbacks
@app.callback(
    Output('segment-sales-bar', 'figure'),
    Output('txn-histogram', 'figure'),
    Output('top-products-bar', 'figure'),
    Output('monthly-sales-line', 'figure'),
    Output('packet-size-preference', 'figure'),
    Output('unit-price-quantity-heatmap', 'figure'),
    Output('forecast-sales-line', 'figure'),
    Input('segment-filter', 'value')
)
def update_dashboard(selected_segment):
    # Filter data based on segment
    filtered_df = df if not selected_segment else df[df['Segment'] == selected_segment].copy()
    
    # Segment Sales Bar Chart
    segment_sales_fig = px.bar(
        segment_sales, x="Segment", y="TOT_SALES", title="Sales by Customer Segment",
        color="Segment", labels={"TOT_SALES": "Total Sales"}
    )
    
    # Transaction Histogram
    txn_hist_fig = px.histogram(
        txn_per_customer, x="Txn Count", nbins=30, title="Transaction Frequency per Customer",
        labels={"Txn Count": "Transaction Count"}
    )
    
    # Top Products Bar Chart
    top_products_fig = px.bar(
        top_products, x="PROD_NAME", y=["TOT_SALES", "PROD_QTY"], barmode="group",
        title="Top 10 Products by Sales and Quantity",
        labels={"value": "Value", "variable": "Metric"}
    )
    
    # Monthly Sales Line Chart
    monthly_sales_fig = px.line(
        monthly_sales, x='DATE', y='TOT_SALES', title="Monthly Sales Trend",
        labels={"DATE": "Month", "TOT_SALES": "Total Sales"}
    )
    
    # Packet Size Preference Boxplot
    filtered_df['PACK_SIZE'] = filtered_df['PROD_NAME'].str.extract(r'(\d+)g').astype(float)
    packet_size_fig = px.box(
        filtered_df, x="Segment", y="PACK_SIZE", title="Packet Size Preference by Segment",
        labels={"PACK_SIZE": "Packet Size (g)"}
    )
    
        # Bubble Chart for Unit Price vs Quantity
    bubble_fig = px.scatter(
        filtered_df,
        x="UNIT_PRICE",
        y="PROD_QTY",
        size="TOT_SALES",
        color="Segment",
        title="Bubble Chart: Unit Price vs Quantity Sold",
        labels={"UNIT_PRICE": "Unit Price", "PROD_QTY": "Quantity", "TOT_SALES": "Total Sales"},
        size_max=40,
        opacity=0.7,
        color_discrete_sequence=px.colors.qualitative.Set2,
        hover_data=["PROD_NAME", "TOT_SALES"]
    )
    
    # Forecasting with ARIMA
    sales_series = monthly_sales.set_index('DATE')['TOT_SALES'].asfreq('MS')
    model = ARIMA(sales_series, order=(1, 1, 1))
    model_fit = model.fit()
    forecast = model_fit.predict(start=len(sales_series), end=len(sales_series) + 5, typ='levels')

    # Combine actual and predicted data
    forecast_df = pd.DataFrame({
        'DATE': pd.date_range(start=sales_series.index[-1], periods=6, freq='MS'),
        'TOT_SALES': forecast,
        'Type': 'Predicted'
    })
    actual_df = monthly_sales.copy()
    actual_df['Type'] = 'Actual'

    combined_sales = pd.concat([actual_df, forecast_df], ignore_index=True)

    # Line chart for actual vs. predicted sales
    forecast_fig = px.line(
        combined_sales, x='DATE', y='TOT_SALES', color='Type',
        title="Actual vs. Predicted Sales",
        labels={"DATE": "Month", "TOT_SALES": "Total Sales", "Type": "Legend"},
        color_discrete_map={"Actual": "blue", "Predicted": "orange"}
    )
    
    return segment_sales_fig, txn_hist_fig, top_products_fig, monthly_sales_fig, packet_size_fig, bubble_fig, forecast_fig

# Run app
if __name__ == '__main__':
    app.run(debug=True)