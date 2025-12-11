import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import sys

def generate_plots(csv_path="experiment_results.csv"):
    """
    Génère les graphiques demandés à partir du fichier CSV de résultats.
    """
    # Check if file exists in current dir or parent dirs
    if not os.path.exists(csv_path):
        # Try looking in src/experiment
        alt_path = os.path.join(os.path.dirname(__file__), "../experiment/experiment_results.csv")
        if os.path.exists(alt_path):
            csv_path = alt_path
        else:
            print(f"Erreur : Fichier {csv_path} introuvable.")
            return

    print(f"Chargement des données depuis {csv_path}...")
    try:
        df = pd.read_csv(csv_path)
    except Exception as e:
        print(f"Erreur lors de la lecture du CSV : {e}")
        return

    if df.empty:
        print("Le fichier CSV est vide.")
        return

    # Set style
    sns.set_theme(style="whitegrid")


    # --- Data Cleaning & Grouping ---
    
    def categorize_fault(fault_desc):
        """Map detailed fault description to high-level category."""
        desc = str(fault_desc).lower()
        if "syntax" in desc: return "Syntax Error"
        if "timeout" in desc: return "Timeout Error"
        if "dependency" in desc or "import" in desc or "module" in desc: return "Dependency Error"
        if "logic" in desc:
            if "assertion" in desc: return "Logic Error (Assertion)"
            if "implementation" in desc: return "Logic Error (Implementation)"
            return "Logic Error"
        if "regex" in desc: return "Regex Error"
        if "typo" in desc: return "Typo Error"
        if "off-by-one" in desc: return "Off-by-one Error"
        if "hard" in desc: return "Hard Error"
        return "Other"

    # Create broader category column
    df['Injection_Category'] = df['Injection_Type'].apply(categorize_fault)
    
    # Clean Diagnosis (remove parens)
    df['Diagnosis_Category'] = df['Error_Category'].apply(lambda x: x.split('(')[0].strip() if isinstance(x, str) else "Unknown")
    
    print("\n📊 Categories found:", df['Injection_Category'].unique())
    
    # 1. Success Rate & Counts (Stacked Bar Chart)
    print("Génération de success_rate_matrix.png (Stacked Bar)...")
    plt.figure(figsize=(10, 6))
    
    # Group by Injection_Category and Success
    counts = df.groupby(['Injection_Category', 'Success']).size().reset_index(name='Count')
    
    # Pivot for stacked bar
    pivot_df = counts.pivot(index='Injection_Category', columns='Success', values='Count').fillna(0)
    # Ensure both 0 (Fail) and 1 (Success) columns exist
    if 0 not in pivot_df.columns: pivot_df[0] = 0
    if 1 not in pivot_df.columns: pivot_df[1] = 0
    
    # Sort by Total Count
    pivot_df['Total'] = pivot_df[0] + pivot_df[1]
    pivot_df = pivot_df.sort_values('Total', ascending=False)
    
    # Plot
    ax = pivot_df[[0, 1]].plot(kind='bar', stacked=True, color=['#e74c3c', '#2ecc71'], figsize=(10, 6), width=0.7)
    
    plt.title('Success Rate by Fault Category', fontsize=14, fontweight='bold')
    plt.xlabel('Fault Category', fontsize=12)
    plt.ylabel('Number of Experiments', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.legend(['Failed', 'Success'], title='Outcome', loc='upper right')
    plt.grid(axis='y', alpha=0.3)
    
    # Add labels
    for c in ax.containers:
        # Only label if > 0
        labels = [int(v) if v > 0 else "" for v in c.datavalues]
        ax.bar_label(c, labels=labels, label_type='center', color='white', weight='bold')
        
    plt.tight_layout()
    plt.savefig('success_rate_matrix.png', dpi=300)
    plt.close()

    # 2. Diagnosis Heatmap (Confusion Matrix)
    print("Génération de diagnosis_heatmap.png...")
    plt.figure(figsize=(10, 8))
    
    # Create confusion matrix: Injection_Category vs Diagnosis_Category
    confusion = pd.crosstab(df['Injection_Category'], df['Diagnosis_Category'])
    
    sns.heatmap(confusion, annot=True, fmt='d', cmap="Blues", cbar_kws={'label': 'Count'})
    
    plt.title('Diagnosis Accuracy: Real Category vs Agent Diagnosis', fontsize=14, fontweight='bold')
    plt.ylabel('Ground Truth (Injection Category)', fontsize=12)
    plt.xlabel('Agent Diagnosis', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig('diagnosis_heatmap.png', dpi=300)
    plt.close()

    # 3. Cost Efficiency (Scatter Plot)
    print("Génération de cost_efficiency.png...")
    plt.figure(figsize=(10, 6))
    
    # Filter out 0 cost as requested (to avoid confusion)
    df_efficiency = df[df['Token_Cost'] > 0]
    
    sns.scatterplot(
        data=df_efficiency, 
        x='Time_To_Heal', 
        y='Token_Cost', 
        hue='Success', 
        style='Success', 
        palette={0: '#e74c3c', 1: '#2ecc71'},
        s=100,
        alpha=0.7,
        edgecolor='k'
    )
    plt.title('Cost Efficiency: Tokens vs Duration', fontsize=14, fontweight='bold')
    plt.xlabel('Duration (seconds)', fontsize=12)
    plt.ylabel('Token Cost', fontsize=12)
    plt.grid(True, alpha=0.3)
    
    # Add note if max token is 0 (meaning tracking is broken)
    if df['Token_Cost'].max() == 0:
        plt.text(0.5, 0.5, "WARNING: Token tracking appears broken (All 0)", 
                 horizontalalignment='center', verticalalignment='center', 
                 transform=plt.gca().transAxes, color='red', fontsize=14, fontweight='bold', alpha=0.5)
    
    plt.tight_layout()
    plt.savefig('cost_efficiency.png', dpi=300)
    plt.close()

    # 4. Feedback Loop Impact (Box Plot)
    print("Génération de feedback_loop_impact.png...")
    plt.figure(figsize=(10, 6))
    
    # Use Injection_Category for cleaner labels
    sns.boxplot(data=df, x='Injection_Category', y='Attempts_Count', hue='Injection_Category', legend=False, palette="Set3")
    
    plt.title('Healing Attempts Required by Category', fontsize=14, fontweight='bold')
    plt.ylabel('Number of Attempts', fontsize=12)
    plt.xlabel('Fault Category', fontsize=12)
    plt.ylim(0, 4)  # Assuming max 3 attempts
    plt.yticks([1, 2, 3])
    plt.xticks(rotation=45, ha='right')
    plt.grid(axis='y', alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('feedback_loop_impact.png', dpi=300)
    plt.close()
    
    print("\n✅ Graphiques générés avec succès (Catégories regroupées) :")
    print("- success_rate_matrix.png")
    print("- diagnosis_heatmap.png")
    print("- cost_efficiency.png")
    print("- feedback_loop_impact.png")

if __name__ == "__main__":
    # Allow passing csv path as argument
    csv_file = sys.argv[1] if len(sys.argv) > 1 else "experiment_results.csv"
    generate_plots(csv_file)
