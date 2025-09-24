import streamlit as st
import streamlit.components.v1 as components

def number_input_with_formatting(label, value=0, key=None, min_value=None, max_value=None, step=1, help=None):
    """
    Lag et tallinput med live formatering (mellomrom mellom tusentall)
    """
    
    # JavaScript og HTML for formatert tallinput
    html_code = f"""
    <div style="margin-bottom: 1rem;">
        <label style="font-size: 0.875rem; font-weight: 600; color: rgb(38, 39, 48); margin-bottom: 0.25rem; display: block;">{label}</label>
        <input 
            type="text" 
            id="formatted_{key}"
            value="{value:,}".replace(",", " ")
            style="
                width: 100%;
                padding: 0.5rem 0.75rem;
                border: 1px solid rgb(200, 204, 209);
                border-radius: 0.375rem;
                font-size: 0.875rem;
                line-height: 1.25rem;
                background-color: white;
                outline: none;
                transition: all 0.2s;
            "
            onkeyup="formatNumber(this)"
            onfocus="this.style.borderColor='rgb(255, 75, 75)'; this.style.boxShadow='0 0 0 1px rgb(255, 75, 75)';"
            onblur="this.style.borderColor='rgb(200, 204, 209)'; this.style.boxShadow='none';"
        />
        <input type="hidden" id="raw_{key}" value="{value}"/>
    </div>
    
    <script>
        function formatNumber(input) {{
            // Hent kun tall fra input (fjern alt annet enn siffer)
            let value = input.value.replace(/[^0-9]/g, '');
            
            // Oppdater hidden input med ren tallverdi
            document.getElementById('raw_{key}').value = value;
            
            // Formater med mellomrom hver tredje siffer
            if (value) {{
                let formattedValue = parseInt(value).toLocaleString('no-NO').replace(/,/g, ' ');
                input.value = formattedValue;
            }} else {{
                input.value = '';
            }}
        }}
        
        // Send verdien tilbake til Streamlit
        document.getElementById('formatted_{key}').addEventListener('input', function() {{
            let rawValue = document.getElementById('raw_{key}').value;
            window.parent.postMessage({{
                type: 'streamlit:setComponentValue',
                value: parseInt(rawValue) || 0
            }}, '*');
        }});
    </script>
    """
    
    # Render komponenten
    result = components.html(html_code, height=80)
    
    # Returner verdien (enten den nye eller eksisterende)
    return result if result is not None else value