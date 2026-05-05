#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from flask import Flask, render_template_string, request, jsonify
import baostock as bs
import pandas as pd
from datetime import datetime

app = Flask(__name__)

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>股息计算器</title>
    <style>
        * { box-sizing: border-box; }
        body { margin: 0; padding: 15px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
        .container { max-width: 600px; margin: 0 auto; background: white; border-radius: 20px; padding: 25px; box-shadow: 0 10px 40px rgba(0,0,0,0.2); }
        h1 { text-align: center; color: #333; margin-bottom: 25px; font-size: 24px; }
        .form-group { margin-bottom: 18px; }
        label { display: block; margin-bottom: 8px; font-weight: 600; color: #555; }
        input[type="text"], input[type="number"] { width: 100%; padding: 14px; border: 2px solid #e0e0e0; border-radius: 12px; font-size: 16px; transition: border-color 0.3s; }
        input[type="text"]:focus, input[type="number"]:focus { border-color: #667eea; outline: none; }
        .date-input { display: flex; align-items: center; gap: 6px; }
        .date-btn { width: 44px; height: 44px; border: none; border-radius: 10px; background: #f0f0f0; cursor: pointer; font-size: 18px; font-weight: bold; color: #667eea; transition: all 0.2s; }
        .date-btn:active { background: #667eea; color: white; transform: scale(0.95); }
        .date-input input { flex: 1; text-align: center; }
        .checkbox-group { display: flex; align-items: center; gap: 10px; padding: 12px; background: #f8f9fa; border-radius: 12px; }
        input[type="checkbox"] { width: 22px; height: 22px; cursor: pointer; }
        .btn { width: 100%; padding: 16px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; border-radius: 12px; font-size: 18px; font-weight: 600; cursor: pointer; transition: transform 0.2s, box-shadow 0.2s; }
        .btn:active { transform: scale(0.98); }
        .btn:disabled { background: #ccc; cursor: not-allowed; }
        .result { margin-top: 25px; padding: 20px; background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%); border-radius: 15px; }
        .result h3 { margin-top: 0; color: #333; border-bottom: 2px solid #667eea; padding-bottom: 10px; }
        .result h4 { color: #667eea; margin-top: 20px; }
        .result p { margin: 8px 0; color: #555; }
        .result .value { font-weight: 600; color: #333; }
        .error { background: #fee; color: #c00; padding: 15px; border-radius: 12px; margin-top: 20px; border-left: 4px solid #c00; }
        .loading { text-align: center; padding: 30px; color: #667eea; }
        .spinner { border: 4px solid #f3f3f3; border-top: 4px solid #667eea; border-radius: 50%; width: 40px; height: 40px; animation: spin 1s linear infinite; margin: 0 auto 15px; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .status { padding: 10px; border-radius: 8px; text-align: center; margin-bottom: 20px; font-weight: 600; }
        .status.online { background: #d4edda; color: #155724; }
        .status.offline { background: #f8d7da; color: #721c24; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📈 股息计算器</h1>
        <div id="status" class="status offline">检查连接中...</div>
        
        <div class="form-group">
            <label>股票代码（6位数字）</label>
            <input type="text" id="code" placeholder="例如：601229" maxlength="6" pattern="[0-9]{6}">
        </div>
        
        <div class="form-group">
            <label>开始日期</label>
            <div class="date-input">
                <button class="date-btn" type="button" onclick="changeDate('start_date', -1, 'year')">−</button>
                <input type="text" id="start_date" value="2020-01-01" readonly>
                <button class="date-btn" type="button" onclick="changeDate('start_date', 1, 'year')">+</button>
            </div>
        </div>
        
        <div class="form-group">
            <label>结束日期</label>
            <div class="date-input">
                <button class="date-btn" type="button" onclick="changeDate('end_date', -1, 'year')">−</button>
                <input type="text" id="end_date" value="2024-12-31" readonly>
                <button class="date-btn" type="button" onclick="changeDate('end_date', 1, 'year')">+</button>
            </div>
        </div>
        
        <div class="form-group">
            <label>初始资金（元）</label>
            <input type="number" id="amount" value="100000" min="1000" step="1000">
        </div>
        
        <div class="form-group">
            <div class="checkbox-group">
                <input type="checkbox" id="reinvest">
                <label for="reinvest" style="margin:0;cursor:pointer;">红利再投资（自动用分红买入股票）</label>
            </div>
        </div>
        
        <button class="btn" id="calcBtn" onclick="calculate()">计算股息收益</button>
        <div id="result"></div>
    </div>

    <script>
        const API_URL = '/calculate';
        
        async function checkStatus() {
            try {
                const response = await fetch('/');
                if (response.ok) {
                    document.getElementById('status').className = 'status online';
                    document.getElementById('status').textContent = '✓ 服务器在线';
                } else {
                    document.getElementById('status').className = 'status offline';
                    document.getElementById('status').textContent = '✗ 服务器离线';
                }
            } catch {
                document.getElementById('status').className = 'status offline';
                document.getElementById('status').textContent = '✗ 连接失败';
            }
        }
        
        function changeDate(fieldId, delta, unit) {
            const input = document.getElementById(fieldId);
            const parts = input.value.split('-');
            let year = parseInt(parts[0]);
            let month = parseInt(parts[1]);
            let day = parseInt(parts[2]);
            
            year += delta;
            
            if (year < 1990) year = 1990;
            if (year > 2025) year = 2025;
            
            input.value = year + '-' + String(month).padStart(2, '0') + '-' + String(day).padStart(2, '0');
        }
        
        async function calculate() {
            const code = document.getElementById('code').value.trim();
            const start_date = document.getElementById('start_date').value;
            const end_date = document.getElementById('end_date').value;
            const amount = parseFloat(document.getElementById('amount').value);
            const reinvest = document.getElementById('reinvest').checked;
            
            if (!code || code.length !== 6 || !/^\d{6}$/.test(code)) {
                document.getElementById('result').innerHTML = '<div class="error">请输入正确的6位数字股票代码</div>';
                return;
            }
            
            if (!amount || amount < 1000) {
                document.getElementById('result').innerHTML = '<div class="error">初始资金至少1000元</div>';
                return;
            }
            
            const btn = document.getElementById('calcBtn');
            btn.disabled = true;
            btn.textContent = '计算中...';
            document.getElementById('result').innerHTML = '<div class="loading"><div class="spinner"></div>正在获取数据并计算...</div>';
            
            try {
                const formData = new FormData();
                formData.append('code', code);
                formData.append('start_date', start_date);
                formData.append('end_date', end_date);
                formData.append('amount', amount);
                formData.append('reinvest', reinvest ? 'on' : 'false');
                
                const response = await fetch(API_URL, {
                    method: 'POST',
                    body: formData
                });
                
                if (!response.ok) throw new Error('HTTP error ' + response.status);
                
                const data = await response.json();
                
                if (data.error) {
                    document.getElementById('result').innerHTML = '<div class="error">' + data.error + '</div>';
                } else {
                    displayResult(data);
                }
            } catch (error) {
                document.getElementById('result').innerHTML = '<div class="error">计算失败：' + error.message + '</div>';
            } finally {
                btn.disabled = false;
                btn.textContent = '计算股息收益';
            }
        }
        
        function displayResult(data) {
            let html = '<div class="result">';
            html += '<h3>📊 计算结果</h3>';
            html += '<p>股票：<span class="value">' + (data.stock_code || '') + ' ' + (data.stock_name || '') + '</span></p>';
            html += '<p>投资周期：<span class="value">' + (data.start_date || '') + ' ~ ' + (data.end_date || '') + '</span></p>';
            html += '<p>初始资金：<span class="value">¥' + (data.start_amount || 0).toLocaleString() + '</span></p>';
            html += '<p>红利再投资：<span class="value">' + (data.reinvest ? '是' : '否') + '</span></p>';
            
            if (data.initial) {
                html += '<h4>📈 初始持仓</h4>';
                html += '<p>建仓日期：<span class="value">' + (data.initial.date || '') + '</span></p>';
                html += '<p>建仓价格：<span class="value">¥' + (data.initial.price || 0).toFixed(2) + '</span></p>';
                html += '<p>买入数量：<span class="value">' + (data.initial.shares || 0).toLocaleString() + '股</span></p>';
                html += '<p>投入成本：<span class="value">¥' + (data.initial.cost || 0).toLocaleString() + '</span></p>';
            }
            
            if (data.dividend_records && data.dividend_records.length > 0) {
                html += '<h4>💰 分红记录（共' + data.dividend_records.length + '次）</h4>';
                data.dividend_records.forEach(record => {
                    html += '<p><span class="value">' + (record.date || '') + '</span>：' + (record.desc || '');
                    if (record.dividend > 0) {
                        html += '，分红：<span class="value">¥' + (record.dividend || 0).toFixed(2) + '</span>';
                    }
                    if (record.bonus_shares > 0) {
                        html += '，送股：<span class="value">' + (record.bonus_shares || 0) + '股</span>';
                    }
                    if (record.reinvest) {
                        html += '，再投资买入：<span class="value">' + (record.reinvest_shares || 0) + '股</span>';
                    }
                    html += '</p>';
                });
            } else {
                html += '<h4>💰 分红记录</h4>';
                html += '<p>该期间无分红记录</p>';
            }
            
            if (data.summary) {
                html += '<h4>🎯 收益汇总</h4>';
                html += '<p>累计股息：<span class="value">¥' + (data.summary.total_dividend || 0).toFixed(2) + '</span></p>';
                if (data.summary.total_bonus_shares > 0) {
                    html += '<p>累计送股：<span class="value">' + (data.summary.total_bonus_shares || 0) + '股</span></p>';
                }
                html += '<p>最终持股：<span class="value">' + (data.summary.final_shares || 0).toLocaleString() + '股</span></p>';
                html += '<p>最终价格：<span class="value">¥' + (data.summary.final_price || 0).toFixed(2) + '</span></p>';
                html += '<p>股票市值：<span class="value">¥' + (data.summary.stock_value || 0).toFixed(2) + '</span></p>';
                html += '<p>现金余额：<span class="value">¥' + (data.summary.cash_balance || 0).toFixed(2) + '</span></p>';
                html += '<p style="font-size:18px;margin-top:15px;padding-top:15px;border-top:2px solid #667eea;">总资产：<span class="value" style="color:#667eea;">¥' + (data.summary.total_asset || 0).toFixed(2) + '</span></p>';
                html += '<p>总收益：<span class="value" style="color:' + (data.summary.total_return >= 0 ? '#28a745' : '#dc3545') + ';">¥' + (data.summary.total_return || 0).toFixed(2) + '</span></p>';
                html += '<p>收益率：<span class="value" style="color:' + (data.summary.return_rate >= 0 ? '#28a745' : '#dc3545') + ';">' + (data.summary.return_rate || 0).toFixed(2) + '%</span></p>';
                html += '<p>年化收益率：<span class="value" style="color:' + (data.summary.annualized_return >= 0 ? '#28a745' : '#dc3545') + ';">' + (data.summary.annualized_return || 0).toFixed(2) + '%</span></p>';
                html += '<p>股息率：<span class="value">' + (data.summary.dividend_yield || 0).toFixed(2) + '%</span></p>';
            }
            
            html += '</div>';
            document.getElementById('result').innerHTML = html;
        }
        
        checkStatus();
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/calculate', methods=['POST'])
def calculate():
    try:
        code = request.form.get('code', '').strip()
        start_date = request.form.get('start_date', '').strip()
        end_date = request.form.get('end_date', '').strip()
        start_amount = float(request.form.get('amount', '100000'))
        reinvest_raw = request.form.get('reinvest', 'false')
        reinvest = reinvest_raw in ['true', 'on']
        
        if not code or len(code) != 6:
            return jsonify({'error': '请输入正确的6位股票代码'})
        
        if not start_date or not end_date:
            return jsonify({'error': '请输入完整的日期范围'})
        
        code = code.zfill(6)
        
        if code.startswith('6'):
            stock_code = f"sh.{code}"
        else:
            stock_code = f"sz.{code}"
        
        stock_name = get_stock_name(code)
        
        bs.login()
        rs = bs.query_history_k_data_plus(stock_code,
            "date,open,close",
            start_date=start_date, end_date=end_date, frequency="d")
        
        if rs.error_code != '0':
            bs.logout()
            return jsonify({'error': f'获取历史数据失败 - {rs.error_msg}'})
        
        data_list = []
        while rs.next():
            data_list.append(rs.get_row_data())
        
        if not data_list:
            bs.logout()
            return jsonify({'error': f'找不到 {code} 的历史数据'})
        
        df = pd.DataFrame(data_list, columns=rs.fields)
        df['close'] = df['close'].astype(float)
        df['open'] = df['open'].astype(float)
        df['date'] = pd.to_datetime(df['date'])
        
        dividend_events = get_all_dividend_data(stock_code, start_date, end_date)
        bs.logout()
        
        first_price = float(df.iloc[0]['close'])
        first_date = df.iloc[0]['date'].strftime('%Y-%m-%d')
        
        shares = (start_amount // (first_price * 100)) * 100
        
        if shares < 100:
            return jsonify({'error': f'资金不足买入1手（需要 {(first_price * 100):.2f} 元/手）'})
        
        cost = shares * first_price
        remaining_cash = start_amount - cost
        
        total_dividend = 0
        total_bonus_shares = 0
        current_shares = shares
        reinvest_cash = remaining_cash
        dividend_records = []
        
        for event in sorted(dividend_events, key=lambda x: x['date']):
            div_date = event['date']
            per_share = event['amount']
            div_desc = event.get('desc', '')
            stock_bonus = event.get('stock_bonus', 0)
            stock_transfer = event.get('stock_transfer', 0)
            
            div_amount = current_shares * per_share
            total_dividend += div_amount
            
            bonus_shares = int(current_shares * (stock_bonus + stock_transfer))
            total_bonus_shares += bonus_shares
            
            record = {
                'date': div_date,
                'desc': div_desc,
                'dividend': div_amount,
                'bonus_shares': bonus_shares,
                'reinvest': False,
                'reinvest_shares': 0,
                'reinvest_price': 0,
                'remaining_cash': 0
            }
            
            if bonus_shares > 0:
                current_shares += bonus_shares
            
            if reinvest and div_amount > 0:
                reinvest_cash += div_amount
                
                price_on_div = get_price_on_date(df, div_date)
                if price_on_div > 0:
                    buy_shares = (reinvest_cash // (price_on_div * 100)) * 100
                    if buy_shares >= 100:
                        buy_cost = buy_shares * price_on_div
                        current_shares += buy_shares
                        reinvest_cash -= buy_cost
                        record['reinvest'] = True
                        record['reinvest_shares'] = buy_shares
                        record['reinvest_price'] = price_on_div
                        record['remaining_cash'] = reinvest_cash
                    else:
                        record['remaining_cash'] = reinvest_cash
                else:
                    record['remaining_cash'] = reinvest_cash
            elif div_amount > 0:
                reinvest_cash += div_amount
                record['remaining_cash'] = reinvest_cash
            
            dividend_records.append(record)
        
        last_price = float(df.iloc[-1]['close'])
        current_value = current_shares * last_price
        total_asset = current_value + reinvest_cash
        total_return = total_asset - start_amount
        return_rate = (total_return / start_amount) * 100
        
        days_diff = (datetime.strptime(end_date, '%Y-%m-%d') - 
                    datetime.strptime(start_date, '%Y-%m-%d')).days
        years_diff = days_diff / 365 if days_diff > 0 else 1
        annualized_return = return_rate / years_diff
        
        dividend_yield = (total_dividend / start_amount) * 100 if total_dividend > 0 else 0
        
        result = {
            'stock_code': code,
            'stock_name': stock_name,
            'start_date': start_date,
            'end_date': end_date,
            'start_amount': start_amount,
            'reinvest': reinvest,
            'initial': {
                'date': first_date,
                'price': first_price,
                'shares': shares,
                'cost': cost,
                'remaining_cash': remaining_cash
            },
            'dividend_records': dividend_records,
            'summary': {
                'total_dividend': total_dividend,
                'total_bonus_shares': total_bonus_shares,
                'final_shares': current_shares,
                'final_price': last_price,
                'stock_value': current_value,
                'cash_balance': reinvest_cash,
                'total_asset': total_asset,
                'total_return': total_return,
                'return_rate': return_rate,
                'annualized_return': annualized_return,
                'dividend_yield': dividend_yield
            }
        }
        
        return jsonify(result)
    
    except Exception as e:
        import traceback
        return jsonify({'error': str(e) + "\n" + traceback.format_exc()})

def get_stock_name(code):
    if code.startswith('6'):
        stock_code = f"sh.{code}"
    else:
        stock_code = f"sz.{code}"
    
    try:
        bs.login()
        rs = bs.query_stock_basic(code=stock_code)
        if rs.error_code == '0' and rs.next():
            name = rs.get_row_data()[1]
            bs.logout()
            return name
    except:
        pass
    return ""

def get_price_on_date(df, date_str):
    try:
        date = pd.to_datetime(date_str)
        mask = df['date'] == date
        if mask.any():
            return float(df.loc[mask, 'open'].iloc[0])
        return 0
    except:
        return 0

def get_all_dividend_data(stock_code, start_date, end_date):
    events = []
    baostock_events = get_dividend_from_baostock(stock_code, start_date, end_date)
    events.extend(baostock_events)
    events = deduplicate_dividends(events)
    return events

def get_dividend_from_baostock(stock_code, start_date, end_date):
    events = []
    try:
        start_year = int(start_date[:4])
        end_year = int(end_date[:4])
        
        for year in range(start_year, end_year + 2):
            rs_dividend = bs.query_dividend_data(code=stock_code, year=str(year), yearType="report")
            while rs_dividend.next():
                row = rs_dividend.get_row_data()
                record_date = row[4]
                pay_date = row[6]
                
                try:
                    stock_bonus = float(row[11]) if row[11] else 0
                except:
                    stock_bonus = 0
                
                try:
                    stock_transfer = float(row[13]) if row[13] else 0
                except:
                    stock_transfer = 0
                
                if not pay_date or pay_date == '':
                    pay_date = row[5]
                if not pay_date or pay_date == '':
                    pay_date = record_date
                
                if not pay_date or pay_date == '' or pay_date < start_date:
                    continue
                
                use_date = pay_date
                
                if use_date > end_date:
                    continue
                
                try:
                    amount = float(row[9]) if row[9] else 0
                except:
                    amount = 0
                
                if amount <= 0 and stock_bonus <= 0 and stock_transfer <= 0:
                    continue
                
                div_desc = row[12]
                if div_desc and div_desc != '':
                    desc = div_desc
                else:
                    parts = []
                    if amount > 0:
                        parts.append(f"10派{amount}元")
                    if stock_bonus > 0:
                        parts.append(f"10送{stock_bonus*10}股")
                    if stock_transfer > 0:
                        parts.append(f"10转{stock_transfer*10}股")
                    desc = "".join(parts)
                
                events.append({
                    'date': use_date,
                    'amount': amount,
                    'stock_bonus': stock_bonus,
                    'stock_transfer': stock_transfer,
                    'desc': desc
                })
    except Exception as e:
        pass
    
    return events

def deduplicate_dividends(events):
    seen = {}
    result = []
    for event in events:
        key = event['date']
        if key not in seen:
            seen[key] = event
            result.append(event)
    return result

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
