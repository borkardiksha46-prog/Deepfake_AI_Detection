// Runtime validation coverage for model information supplied by the backend.
import assert from "node:assert/strict";
import React from "react";
import { after, before, describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import react from "@vitejs/plugin-react";
import { createServer } from "vite";

describe("AboutPage model information", () => {
  let vite;
  let AboutPage;
  let HistoryPage;

  before(async () => {
    vite = await createServer({
      configFile: false,
      root: process.cwd(),
      plugins: [react()],
      optimizeDeps: { noDiscovery: true },
      server: { middlewareMode: true, hmr: false },
      appType: "custom",
    });
    ({ default: AboutPage } = await vite.ssrLoadModule("/src/pages/AboutPage.jsx"));
    ({ default: HistoryPage } = await vite.ssrLoadModule("/src/pages/HistoryPage.jsx"));
  });

  after(async () => {
    await vite?.close();
  });

  it("renders model facts and evaluation metrics supplied by the API", () => {
    const markup = renderToStaticMarkup(
      React.createElement(AboutPage, {
        health: {
          checking: false,
          server: true,
          model_loaded: true,
          model_mode: "production",
          model_info: {
            name: "resnet",
            version: "1.0",
            image_size: 224,
            evaluation_metrics: {
              accuracy: 0.762,
              precision: 0.803,
              recall: 0.694,
              f1: 0.745,
              roc_auc: 0.842,
            },
            frequency_branch: null,
            fusion_method: null,
          },
        },
      }),
    );

    assert.match(markup, /Model availability/);
    assert.match(markup, /resnet/);
    assert.match(markup, /76\.2%/);
    assert.match(markup, /Not available on the loaded checkpoint/);
    assert.match(markup, /<summary>Technical details<\/summary>/);
  });

  it("does not claim the model is available or invent missing metrics", () => {
    const markup = renderToStaticMarkup(
      React.createElement(AboutPage, {
        health: { checking: false, server: false, model_loaded: false },
      }),
    );

    assert.match(markup, /<strong>Unavailable<\/strong>/);
    assert.doesNotMatch(markup, /Test accuracy/);
    assert.doesNotMatch(markup, /ROC-AUC/);
    assert.doesNotMatch(markup, /Model ready/);
  });

  it("renders history summary cards with counts supplied by the backend", () => {
    const markup = renderToStaticMarkup(
      React.createElement(HistoryPage, {
        refreshVersion: 0,
        onHistoryChanged() {},
        statistics: {
          total: 38,
          real_count: 9,
          ai_generated_count: 4,
          no_verdict_count: 25,
        },
      }),
    );

    assert.match(markup, /Images Analyzed/);
    assert.match(markup, /Real Image/);
    assert.match(markup, /AI-Generated Image/);
    assert.match(markup, /Unable to Determine/);
    assert.match(markup, /<strong>38<\/strong>/);
    assert.match(markup, /<strong>9<\/strong>/);
    assert.match(markup, /<strong>4<\/strong>/);
    assert.match(markup, /<strong>25<\/strong>/);
  });
});
