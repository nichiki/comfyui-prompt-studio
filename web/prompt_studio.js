import { app } from "../../scripts/app.js";
import { ComfyWidgets } from "../../scripts/widgets.js";

app.registerExtension({
    name: "Comfy.PromptStudio",
    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        // PromptEnhancer - Display output
        if (nodeData.name === "PromptEnhancer") {
            // Add displayed_text widget on node creation
            const onNodeCreated = nodeType.prototype.onNodeCreated;
            nodeType.prototype.onNodeCreated = function () {
                onNodeCreated?.apply(this, arguments);

                // Create multiline text widget for output display
                const widget = ComfyWidgets["STRING"](this, "displayed_text", ["STRING", { multiline: true }], app);
                const textWidget = widget.widget;
                textWidget.inputEl.readOnly = true;
                textWidget.inputEl.disabled = true;
                textWidget.inputEl.style.opacity = "0.8";
                textWidget.inputEl.style.cursor = "default";
                textWidget.inputEl.placeholder = "(Enhanced prompt will appear here)";
                textWidget.value = "";

                // Set initial size
                this.setSize([400, 300]);
            };

            // Update displayed_text when executed
            const onExecuted = nodeType.prototype.onExecuted;
            nodeType.prototype.onExecuted = function (message) {
                onExecuted?.apply(this, arguments);

                if (message.text) {
                    const text = message.text[0];

                    // Find the text widget and update its value
                    const textWidget = this.widgets?.find(w => w.name === "displayed_text");
                    if (textWidget) {
                        textWidget.value = text;
                        // Force update the input element
                        if (textWidget.inputEl) {
                            textWidget.inputEl.value = text;
                        }
                    }

                    // Resize node to fit content
                    const minHeight = 300;
                    const size = this.computeSize();
                    size[1] = Math.max(size[1], minHeight);
                    this.setSize(size);
                }
            };
        }
    },
});
