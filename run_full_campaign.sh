#!/bin/bash
# Complete campaign execution with auto-visualization

echo "================================================================================"
echo "  AGENTIC-HEALER FULL CAMPAIGN WITH VISUALIZATIONS"
echo "================================================================================"
echo ""

# Export API key
export OPENAI_API_KEY=""

echo "Step 1/3: Running healing campaign (30 iterations)..."
echo "This will take approximately 30-40 minutes..."
echo ""

python3 src/experiment/autogen_campaign_runner.py

if [ $? -ne 0 ]; then
    echo "❌ Campaign failed!"
    exit 1
fi

echo ""
echo "✅ Campaign completed successfully!"
echo ""
echo "Step 2/3: Generating visualizations..."
python3 src/analysis/visualize.py

if [ $? -ne 0 ]; then
    echo "❌ Visualization generation failed!"
    exit 1
fi

echo ""
echo "✅ Visualizations generated!"
echo ""
echo "Step 3/3: Checking generated files..."
echo ""

ls -lh *.png experiment_results.csv 2>/dev/null | tail -n +2

echo ""
echo "================================================================================"
echo "  ✅ COMPLETE! All visualizations and data ready."
echo "================================================================================"
echo ""
echo "Generated files:"
echo "  📊 success_rate_matrix.png"
echo "  📊 diagnosis_heatmap.png"  
echo "  📊 feedback_loop_impact.png"
echo "  📊 cost_efficiency.png"
echo "  📄 experiment_results.csv"
echo ""
