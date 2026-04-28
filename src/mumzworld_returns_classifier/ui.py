"""Gradio UI for the return reason classifier."""

from __future__ import annotations

import gradio as gr

from .classify import classify_return_reason
from .models import ClassificationInput


SAMPLE_CASES = [
    {
        "label": "Broken item (EN)",
        "text": "The stroller arrived broken. I want a refund.",
    },
    {
        "label": "Wrong size (EN)",
        "text": "I need to exchange this for a different size.",
    },
    {
        "label": "Store credit (EN)",
        "text": "Just give me store credit instead of a refund.",
    },
    {
        "label": "Broken item (AR)",
        "text": "المنتج وصلني مكسور وأريد استرجاع أموالي.",
    },
    {
        "label": "Complaint (EN)",
        "text": "This is unacceptable! I want to file a formal complaint.",
    },
]


def build_demo() -> gr.Blocks:
    """Build the Gradio demo interface."""
    with gr.Blocks(title="Mumzworld Return Reason Classifier") as demo:
        gr.Markdown(
            """
            # Mumzworld Return Reason Classifier
            
            Classify customer return reasons into refund, exchange, store credit, or escalate.
            Supports English and Arabic with grounded reasoning and confidence scoring.
            """
        )
        
        with gr.Row():
            sample_dropdown = gr.Dropdown(
                choices=[c["label"] for c in SAMPLE_CASES],
                value=SAMPLE_CASES[0]["label"],
                label="Sample Input",
            )
        
        with gr.Row():
            reason_text = gr.Textbox(
                value=SAMPLE_CASES[0]["text"],
                label="Return Reason (English or Arabic)",
                lines=4,
            )
        
        with gr.Row():
            classify_btn = gr.Button("Classify", variant="primary")
        
        with gr.Row():
            with gr.Column():
                reason_output = gr.Textbox(label="Reason", interactive=False)
                confidence_output = gr.Number(label="Confidence", interactive=False)
                language_output = gr.Textbox(label="Language Detected", interactive=False)
            
            with gr.Column():
                grounded_output = gr.Checkbox(label="Grounded", interactive=False)
                confidence_level_output = gr.Textbox(label="Confidence Level", interactive=False)
                next_actions_output = gr.Textbox(label="Next Actions", interactive=False)
        
        with gr.Row():
            reasoning_en_output = gr.Textbox(label="Reasoning (English)", interactive=False, lines=2)
        
        with gr.Row():
            reasoning_ar_output = gr.Textbox(label="Reasoning (Arabic)", interactive=False, lines=2)
        
        with gr.Row():
            evidence_output = gr.Textbox(label="Evidence (Supporting Snippets)", interactive=False, lines=3)
        
        def load_sample(choice: str) -> str:
            """Load a sample case."""
            selected = next(c for c in SAMPLE_CASES if c["label"] == choice)
            return selected["text"]
        
        def classify(text: str) -> tuple[str, float, str, bool, str, str, str, str, str]:
            """Classify and return results."""
            input_data = ClassificationInput(reason_text=text)
            result = classify_return_reason(input_data)
            
            evidence_str = ""
            if result.evidence:
                evidence_str = "\n".join(
                    f"• {e.keyword} ({e.relevance:.2f}): \"{e.snippet[:50]}...\""
                    if len(e.snippet) > 50
                    else f"• {e.keyword} ({e.relevance:.2f}): \"{e.snippet}\""
                    for e in result.evidence
                )
            else:
                evidence_str = "(No supporting evidence found)"
            
            next_actions_str = ", ".join(result.next_actions) if result.next_actions else "None"
            
            return (
                result.reason.value,
                result.confidence,
                result.language_detected.value,
                result.grounded,
                result.confidence_level.value,
                next_actions_str,
                result.reasoning_en,
                result.reasoning_ar,
                evidence_str,
            )
        
        sample_dropdown.change(load_sample, inputs=[sample_dropdown], outputs=[reason_text])
        
        classify_btn.click(
            classify,
            inputs=[reason_text],
            outputs=[
                reason_output,
                confidence_output,
                language_output,
                grounded_output,
                confidence_level_output,
                next_actions_output,
                reasoning_en_output,
                reasoning_ar_output,
                evidence_output,
            ],
        )
    
    return demo
