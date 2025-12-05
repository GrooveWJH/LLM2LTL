"""
Clean visualization for state machines using Rich and Plotly.
Extracted from over-engineered visualization module.
"""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax
from typing import Dict, Any, List
import plotly.graph_objects as go
import networkx as nx


class StateMachineVisualizer:
    """Simple, focused state machine visualizer."""

    def __init__(self):
        self.console = Console()

    def show_llm_output(self, response: str) -> None:
        """Display LLM response with syntax highlighting."""
        self.console.print()
        self.console.print(Panel(
            Syntax(response, "text", theme="monokai", line_numbers=False),
            title="[bold green]📄 LLM生成的规范[/bold green]",
            border_style="green"
        ))

    def show_analysis(self, result: Dict[str, Any]) -> None:
        """Display state machine analysis results."""
        if not result.get('success', False):
            self.console.print("❌ 无状态机信息（合成失败）", style="red")
            return

        controller = result['controller']
        parsed = result.get('parsed_spec', {})
        stats = result.get('stats', {})

        # Create summary table
        summary_table = Table(show_header=True, header_style="bold cyan")
        summary_table.add_column("指标", style="dim")
        summary_table.add_column("数值", style="green")

        summary_table.add_row("状态数量", str(stats.get('states', 0)))
        summary_table.add_row("转换数量", str(stats.get('transitions', 0)))
        summary_table.add_row("环境变量", str(stats.get('env_vars', 0)))
        summary_table.add_row("系统变量", str(stats.get('sys_vars', 0)))
        summary_table.add_row("约束总数", str(stats.get('total_constraints', 0)))

        # Create transitions table
        transitions_table = self._create_transitions_table(controller)

        # Display results
        self.console.print()
        self.console.print(Panel(
            summary_table,
            title="[bold blue]📊 状态机统计[/bold blue]",
            border_style="blue"
        ))

        self.console.print(Panel(
            transitions_table,
            title="[bold magenta]🔄 状态转换[/bold magenta]",
            border_style="magenta"
        ))

    def _create_transitions_table(self, controller) -> Table:
        """Create table showing all state transitions."""
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("源状态", style="cyan")
        table.add_column("目标状态", style="yellow")
        table.add_column("转换条件", style="green")

        transitions = list(controller.edges(data=True))

        for src, dst, edge_data in transitions:
            # Format transition condition
            if edge_data:
                condition = ", ".join([f"{k}={'T' if v else 'F'}" for k, v in edge_data.items()])
            else:
                condition = "无条件"

            table.add_row(str(src), str(dst), condition)

        return table

    def create_graph(self, result: Dict[str, Any]) -> go.Figure:
        """Create interactive state machine graph using Plotly + NetworkX."""
        if not result.get('success', False):
            return None

        controller = result['controller']
        transitions = list(controller.edges(data=True))

        # Create NetworkX graph for layout
        G = nx.DiGraph()
        node_labels = {}

        # Add nodes and edges
        for src, dst, edge_data in transitions:
            G.add_edge(src, dst)

            # Create node labels
            if src not in node_labels:
                node_labels[src] = self._get_node_label(src, transitions)
            if dst not in node_labels:
                node_labels[dst] = self._get_node_label(dst, transitions)

        # Calculate layout
        pos = nx.spring_layout(G, k=2, iterations=50)

        # Create edge traces
        edge_trace = []
        for edge in G.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]

            edge_trace.append(go.Scatter(
                x=[x0, x1, None],
                y=[y0, y1, None],
                mode='lines',
                line=dict(width=2, color='#888'),
                hoverinfo='none',
                showlegend=False
            ))

        # Create node trace
        node_x = []
        node_y = []
        node_text = []
        node_colors = []

        for node in G.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            node_text.append(node_labels.get(node, str(node)))

            # Color initial state differently
            if str(node) == 'Sinit':
                node_colors.append('lightgreen')
            else:
                node_colors.append('lightblue')

        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode='markers+text',
            text=node_text,
            textposition="middle center",
            marker=dict(
                size=50,
                color=node_colors,
                line=dict(width=2, color='black')
            ),
            hoverinfo='text',
            showlegend=False
        )

        # Create figure
        fig = go.Figure(
            data=[node_trace] + edge_trace,
            layout=go.Layout(
                title={
                    'text': '状态机转换图',
                    'font': {'size': 16}
                },
                showlegend=False,
                hovermode='closest',
                margin=dict(b=20, l=5, r=5, t=40),
                annotations=[dict(
                    text="状态机可视化 - 节点表示状态，箭头表示转换",
                    showarrow=False,
                    xref="paper", yref="paper",
                    x=0.005, y=-0.002, xanchor='left', yanchor='bottom',
                    font=dict(color="gray", size=12)
                )],
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
            )
        )

        return fig

    def _get_node_label(self, node, transitions) -> str:
        """Get display label for a node."""
        # Find variable combination for this node
        for src, dst, edge_data in transitions:
            if dst == node and edge_data:
                combo = {k: 'T' if v else 'F' for k, v in edge_data.items()}
                return f"{node}<br>({combo})"

        if str(node) == 'Sinit':
            return "Sinit<br>(初始)"
        return str(node)

    def save_graph(self, fig: go.Figure, base_name: str = "state_machine") -> None:
        """Save graph to HTML and PNG files."""
        if fig:
            fig.write_html(f"{base_name}.html")
            fig.write_image(f"{base_name}.png")
            self.console.print(f"✅ 状态机图形已保存:")
            self.console.print(f"    📄 HTML版本: {base_name}.html")
            self.console.print(f"    🖼️  PNG版本: {base_name}.png")


def create_visualizer() -> StateMachineVisualizer:
    """Factory function to create visualizer."""
    return StateMachineVisualizer()