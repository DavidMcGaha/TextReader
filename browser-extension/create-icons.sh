#!/bin/bash
# Script to create simple PNG icons from SVG using ImageMagick (if available)
# For now, creates SVG that can be manually converted

cat > icons/icon.svg << 'SVGEOF'
<svg width="128" height="128" viewBox="0 0 128 128" xmlns="http://www.w3.org/2000/svg">
  <!-- Gradient background -->
  <defs>
    <linearGradient id="grad1" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#667eea;stop-opacity:1" />
      <stop offset="100%" style="stop-color:#764ba2;stop-opacity:1" />
    </linearGradient>
  </defs>
  
  <!-- Background circle -->
  <circle cx="64" cy="64" r="60" fill="url(#grad1)"/>
  
  <!-- Book icon -->
  <rect x="35" y="40" width="38" height="48" fill="white" opacity="0.9" rx="2"/>
  <line x1="54" y1="40" x2="54" y2="88" stroke="#667eea" stroke-width="2"/>
  <line x1="40" y1="52" x2="68" y2="52" stroke="#667eea" stroke-width="1" opacity="0.5"/>
  <line x1="40" y1="60" x2="68" y2="60" stroke="#667eea" stroke-width="1" opacity="0.5"/>
  <line x1="40" y1="68" x2="68" y2="68" stroke="#667eea" stroke-width="1" opacity="0.5"/>
  <line x1="40" y1="76" x2="68" y2="76" stroke="#667eea" stroke-width="1" opacity="0.5"/>
  
  <!-- Headphone icon -->
  <path d="M 75 55 Q 75 45, 85 45 Q 95 45, 95 55 L 95 70 Q 95 75, 90 75 L 85 75 Q 80 75, 80 70 L 80 60" 
        fill="white" stroke="white" stroke-width="2"/>
  <circle cx="85" cy="38" r="15" fill="none" stroke="white" stroke-width="3"/>
</svg>
SVGEOF

echo "SVG icon created at icons/icon.svg"
echo ""
echo "To create PNG icons, you can:"
echo "1. Use online converter: https://cloudconvert.com/svg-to-png"
echo "2. Use ImageMagick (if installed):"
echo "   convert icons/icon.svg -resize 16x16 icons/icon16.png"
echo "   convert icons/icon.svg -resize 32x32 icons/icon32.png"
echo "   convert icons/icon.svg -resize 48x48 icons/icon48.png"
echo "   convert icons/icon.svg -resize 128x128 icons/icon128.png"
echo ""
echo "3. Use GIMP, Inkscape, or any image editor"
