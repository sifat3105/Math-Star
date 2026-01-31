# widgets.py
from django import forms
from django.utils.safestring import mark_safe

class EmojiPickerWidget(forms.TextInput):
    class Media:
        js = ["https://cdn.jsdelivr.net/npm/@joeattardi/emoji-button@4.6.2/dist/index.js"]
        css = {
            "all": ["https://cdn.jsdelivr.net/npm/@joeattardi/emoji-button@4.6.2/dist/style.css"]
        }

    def render(self, name, value, attrs=None, renderer=None):
        html = super().render(name, value, attrs, renderer)
        js = f"""
        <script>
        document.addEventListener('DOMContentLoaded', function() {{
            const input = document.getElementById('id_{name}');
            if (!input) return;

            const picker = new EmojiButton({{
                position: 'bottom-start',
                showPreview: false,
                showRecents: true,
                theme: 'auto'
            }});

            input.addEventListener('focus', () => picker.togglePicker(input));
            picker.on('emoji', emoji => input.value = emoji);
        }});
        </script>
        """
        return mark_safe(html + js)
