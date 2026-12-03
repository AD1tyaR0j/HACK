(() => {
  "use strict";

  const state = {
    samples: [],
    activeSampleId: null,
    aiAvailable: false,
    analysis: null,
    replyResult: null,
    briefEdits: {},
    checklistState: [],
    questionsState: [],
    focusedItemId: null,
    activeTab: "review",
  };

  // DOM Elements
  const el = {
    aiToggleWrap: document.getElementById("ai-toggle-wrap"),
    useAiCheckbox: document.getElementById("use-ai-checkbox"),
    aiToggleLabel: document.getElementById("ai-toggle-label"),
    modePill: document.getElementById("mode-pill"),
    groundingPill: document.getElementById("grounding-pill"),
    inputSection: document.getElementById("input-section"),
    sampleBar: document.getElementById("sample-bar"),
    requestInput: document.getElementById("request-input"),
    charCount: document.getElementById("char-count"),
    clearBtn: document.getElementById("clear-btn"),
    analyzeBtn: document.getElementById("analyze-btn"),
    errorBanner: document.getElementById("error-banner"),
    workspaceSection: document.getElementById("workspace-section"),
    toolbarSummary: document.getElementById("toolbar-summary"),
    editOriginalBtn: document.getElementById("edit-original-btn"),
    newRequestBtn: document.getElementById("new-request-btn"),
    phraseCountLabel: document.getElementById("phrase-count-label"),
    originalHighlighted: document.getElementById("original-highlighted"),
    replyInput: document.getElementById("reply-input"),
    fillSampleReplyBtn: document.getElementById("fill-sample-reply-btn"),
    clearReplyBtn: document.getElementById("clear-reply-btn"),
    applyReplyBtn: document.getElementById("apply-reply-btn"),
    replyHighlightedWrap: document.getElementById("reply-highlighted-wrap"),
    replyStatsLabel: document.getElementById("reply-stats-label"),
    replyHighlighted: document.getElementById("reply-highlighted"),
    tabButtons: Array.from(document.querySelectorAll(".tab-btn")),
    tabBtnDiff: document.getElementById("tab-btn-diff"),
    panels: {
      review: document.getElementById("panel-review"),
      brief: document.getElementById("panel-brief"),
      checklist: document.getElementById("panel-checklist"),
      questions: document.getElementById("panel-questions"),
      diff: document.getElementById("panel-diff"),
    },
    counts: {
      review: document.getElementById("count-review"),
      brief: document.getElementById("count-brief"),
      checklist: document.getElementById("count-checklist"),
      questions: document.getElementById("count-questions"),
      diff: document.getElementById("count-diff"),
    },
    groundingCallout: document.getElementById("grounding-callout"),
    reviewGroups: document.getElementById("review-groups"),
    briefEditor: document.getElementById("brief-editor"),
    resetBriefBtn: document.getElementById("reset-brief-btn"),
    copyBriefBtn: document.getElementById("copy-brief-btn"),
    copyBriefMdBtn: document.getElementById("copy-brief-md-btn"),
    checklistContainer: document.getElementById("checklist-container"),
    copyChecklistBtn: document.getElementById("copy-checklist-btn"),
    addChecklistForm: document.getElementById("add-checklist-form"),
    newChecklistInput: document.getElementById("new-checklist-input"),
    newChecklistSection: document.getElementById("new-checklist-section"),
    wrapMessageCheckbox: document.getElementById("wrap-message-checkbox"),
    questionsContainer: document.getElementById("questions-container"),
    copyQuestionsRawBtn: document.getElementById("copy-questions-raw-btn"),
    copyQuestionsMsgBtn: document.getElementById("copy-questions-msg-btn"),
    diffSummaryBanner: document.getElementById("diff-summary-banner"),
    diffOnlyChangedCheckbox: document.getElementById("diff-only-changed-checkbox"),
    diffContainer: document.getElementById("diff-container"),
    toast: document.getElementById("toast"),
  };

  let toastTimer = null;
  function showToast(message) {
    el.toast.textContent = message;
    el.toast.classList.remove("hidden");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.toast.classList.add("hidden"), 2400);
  }

  function showError(message) {
    if (!message) {
      el.errorBanner.textContent = "";
      el.errorBanner.classList.add("hidden");
      return;
    }
    el.errorBanner.textContent = message;
    el.errorBanner.classList.remove("hidden");
  }

  async function copyToClipboard(text, successMsg) {
    try {
      await navigator.clipboard.writeText(text);
      showToast(successMsg);
    } catch {
      const tmp = document.createElement("textarea");
      tmp.value = text;
      document.body.appendChild(tmp);
      tmp.select();
      document.execCommand("copy");
      document.body.removeChild(tmp);
      showToast(successMsg);
    }
  }

  function statusLabel(status) {
    switch (status) {
      case "confirmed":
        return "Confirmed";
      case "confirmed_out_of_scope":
        return "Confirmed (out of scope)";
      case "partial":
        return "Partial";
      case "unclear":
        return "Unclear";
      case "missing":
        return "Missing";
      default:
        return status;
    }
  }

  function badgeClassForStatus(status) {
    if (status === "confirmed") return "badge-confirmed";
    if (status === "confirmed_out_of_scope") return "badge-oos";
    if (status === "unclear" || status === "partial") return "badge-unclear";
    return "badge-missing";
  }

  function updateHeaderStatus(analysis) {
    if (!analysis) {
      el.groundingPill.classList.add("hidden");
      el.modePill.className = "pill pill-mode";
      el.modePill.textContent = state.aiAvailable ? "Ready · Rules + AI optional" : "Offline-safe rules engine";
      return;
    }

    el.groundingPill.textContent = analysis.grounding.statement;
    el.groundingPill.classList.remove("hidden");
    el.groundingPill.title = `${analysis.grounding.verified_confirmed}/${analysis.grounding.total_confirmed} confirmed verified · ${analysis.grounding.rejected_ungrounded} ungrounded rejected`;

    if (analysis.mode_used === "hybrid_ai") {
      el.modePill.className = "pill pill-mode ai-active";
      el.modePill.textContent = "Hybrid: Rules + AI (quote-checked)";
    } else if (analysis.mode_used === "rules_fallback") {
      el.modePill.className = "pill pill-mode fallback";
      el.modePill.textContent = "Rules fallback (offline-safe)";
      el.modePill.title = analysis.ai_fallback_reason || "";
    } else {
      el.modePill.className = "pill pill-mode";
      el.modePill.textContent = "Offline-safe rules engine";
    }
  }

  function switchTab(tabName) {
    state.activeTab = tabName;
    el.tabButtons.forEach((btn) => {
      const isMatch = btn.dataset.tab === tabName;
      btn.classList.toggle("active", isMatch);
      btn.setAttribute("aria-selected", isMatch ? "true" : "false");
    });
    Object.entries(el.panels).forEach(([key, panel]) => {
      panel.classList.toggle("hidden", key !== tabName);
      panel.classList.toggle("active", key === tabName);
    });
  }

  /**
   * Build non-overlapping character segments from vague terms and verified items.
   * Priority: vague word > confirmed_out_of_scope > unclear > confirmed.
   */
  function renderHighlightedText(container, text, items, vagueTerms, sourceFilter) {
    container.replaceChildren();
    if (!text) return;

    const len = text.length;
    const priorityMap = {
      confirmed: 1,
      unclear: 2,
      confirmed_out_of_scope: 3,
      vague: 4,
    };

    const charMeta = new Array(len).fill(null);

    const applySpan = (start, end, kind, tooltip, itemId) => {
      const s = Math.max(0, start);
      const e = Math.min(len, end);
      const p = priorityMap[kind] || 0;
      for (let i = s; i < e; i += 1) {
        const cur = charMeta[i];
        if (!cur || p > cur.priority) {
          charMeta[i] = { kind, tooltip, itemId, priority: p };
        }
      }
    };

    items
      .filter((it) => it.source === sourceFilter && it.status !== "missing" && it.start !== null)
      .forEach((it) => {
        const hlStart = it.highlight_start !== null ? it.highlight_start : it.start;
        const hlEnd = it.highlight_end !== null ? it.highlight_end : it.end;
        const tip =
          it.status === "unclear"
            ? `${it.field_label} (Unclear): ${it.reason || it.quote}`
            : `${it.field_label} (${statusLabel(it.status)}): ${it.value}`;
        applySpan(hlStart, hlEnd, it.status, tip, it.id);
      });

    vagueTerms
      .filter((vt) => vt.source === sourceFilter)
      .forEach((vt) => {
        const linkedItem = items.find(
          (it) =>
            it.source === sourceFilter &&
            it.status === "unclear" &&
            it.start !== null &&
            it.start <= vt.start &&
            it.end >= vt.end
        );
        const tip = `Vague/hedged term "${vt.word}": ${vt.missing_decision}`;
        applySpan(vt.start, vt.end, "vague", tip, linkedItem ? linkedItem.id : null);
      });

    // Group adjacent chars with identical segment metadata into DOM spans.
    let i = 0;
    while (i < len) {
      const meta = charMeta[i];
      let j = i + 1;
      while (
        j < len &&
        ((meta === null && charMeta[j] === null) ||
          (meta !== null &&
            charMeta[j] !== null &&
            meta.kind === charMeta[j].kind &&
            meta.itemId === charMeta[j].itemId &&
            meta.tooltip === charMeta[j].tooltip))
      ) {
        j += 1;
      }

      const sliceText = text.slice(i, j);
      if (!meta) {
        container.appendChild(document.createTextNode(sliceText));
      } else {
        const span = document.createElement("span");
        span.textContent = sliceText;
        span.className = "hl-span";
        if (meta.kind === "confirmed") span.classList.add("hl-confirmed");
        else if (meta.kind === "confirmed_out_of_scope") span.classList.add("hl-oos");
        else if (meta.kind === "unclear") span.classList.add("hl-unclear");
        else if (meta.kind === "vague") span.classList.add("hl-vague");

        if (meta.tooltip) span.title = meta.tooltip;
        span.dataset.start = String(i);
        span.dataset.end = String(j);
        if (meta.itemId) {
          span.dataset.itemId = meta.itemId;
          span.addEventListener("click", () => focusReviewItem(meta.itemId));
        }
        container.appendChild(span);
      }
      i = j;
    }
  }

  function focusHighlightForItem(item) {
    state.focusedItemId = item.id;
    document.querySelectorAll(".hl-focused").forEach((node) => node.classList.remove("hl-focused"));

    const container = item.source === "reply" ? el.replyHighlighted : el.originalHighlighted;
    const spans = Array.from(container.querySelectorAll(".hl-span"));
    const matching = spans.filter((sp) => {
      const s = Number(sp.dataset.start);
      const e = Number(sp.dataset.end);
      if (sp.dataset.itemId === item.id) return true;
      return item.start !== null && item.end !== null && s < item.end && item.start < e;
    });

    matching.forEach((sp) => sp.classList.add("hl-focused"));
    if (matching.length > 0) {
      matching[0].scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  function focusReviewItem(itemId) {
    switchTab("review");
    const card = document.querySelector(`.review-card[data-item-id="${CSS.escape(itemId)}"]`);
    if (card) {
      card.scrollIntoView({ behavior: "smooth", block: "center" });
      card.classList.add("hl-focused");
      setTimeout(() => card.classList.remove("hl-focused"), 1400);
    }
  }

  function renderToolbarAndCounts(analysis) {
    const confirmedCount = analysis.items.filter(
      (it) => it.status === "confirmed" || it.status === "confirmed_out_of_scope"
    ).length;
    const unclearCount = analysis.items.filter((it) => it.status === "unclear").length;
    const missingCount = analysis.items.filter((it) => it.status === "missing").length;

    el.toolbarSummary.replaceChildren();
    const mkChip = (cls, label) => {
      const span = document.createElement("span");
      span.className = `stat-chip ${cls}`;
      span.textContent = label;
      return span;
    };

    el.toolbarSummary.appendChild(mkChip("confirmed", `${confirmedCount} Confirmed`));
    el.toolbarSummary.appendChild(mkChip("unclear", `${unclearCount} Unclear`));
    el.toolbarSummary.appendChild(mkChip("missing", `${missingCount} Missing`));
    el.toolbarSummary.appendChild(
      mkChip("", `${analysis.vague_terms.length} Vague/Hedged Words`)
    );

    el.phraseCountLabel.textContent = `${analysis.phrases.length} phrases parsed · ${analysis.original_text.length} chars`;
    el.counts.review.textContent = String(analysis.items.length);
    el.counts.brief.textContent = String(analysis.brief_fields.length);
    el.counts.checklist.textContent = String(state.checklistState.length);
    el.counts.questions.textContent = String(state.questionsState.length);
  }

  function renderReviewTab(analysis) {
    el.groundingCallout.replaceChildren();
    const leftSpan = document.createElement("span");
    leftSpan.textContent = analysis.grounding.statement;
    const rightSpan = document.createElement("span");
    rightSpan.className = "small";
    rightSpan.textContent = `${analysis.grounding.verified_confirmed}/${analysis.grounding.total_confirmed} confirmed verified · ${analysis.grounding.rejected_ungrounded} ungrounded rejected`;
    el.groundingCallout.append(leftSpan, rightSpan);

    el.reviewGroups.replaceChildren();

    const groups = [
      {
        title: "Confirmed",
        items: analysis.items.filter(
          (it) => it.status === "confirmed" || it.status === "confirmed_out_of_scope"
        ),
      },
      {
        title: "Unclear (Needs Clarification)",
        items: analysis.items.filter((it) => it.status === "unclear"),
      },
      {
        title: "Missing (Not Mentioned)",
        items: analysis.items.filter((it) => it.status === "missing"),
      },
    ];

    groups.forEach((group) => {
      const section = document.createElement("div");
      section.className = "review-group";

      const title = document.createElement("h4");
      title.className = "review-group-title";
      title.textContent = `${group.title} (${group.items.length})`;
      section.appendChild(title);

      if (group.items.length === 0) {
        const empty = document.createElement("div");
        empty.className = "empty-note";
        empty.textContent = `No ${group.title.toLowerCase()} items.`;
        section.appendChild(empty);
        el.reviewGroups.appendChild(section);
        return;
      }

      const list = document.createElement("div");
      list.className = "review-list";

      group.items.forEach((item) => {
        const card = document.createElement("div");
        card.className = `review-card status-${item.status}`;
        card.dataset.itemId = item.id;

        if (item.quote) {
          card.classList.add("clickable");
          card.addEventListener("click", () => focusHighlightForItem(item));
        }

        const top = document.createElement("div");
        top.className = "review-card-top";

        const topLeft = document.createElement("div");
        topLeft.className = "btn-row";
        const fieldTag = document.createElement("span");
        fieldTag.className = "field-tag";
        fieldTag.textContent = item.field_label;
        topLeft.appendChild(fieldTag);

        if (item.source === "reply") {
          const srcTag = document.createElement("span");
          srcTag.className = "source-badge";
          srcTag.textContent = "From client reply";
          topLeft.appendChild(srcTag);
        }

        const badge = document.createElement("span");
        badge.className = `status-badge ${badgeClassForStatus(item.status)}`;
        badge.textContent = statusLabel(item.status);

        top.append(topLeft, badge);
        card.appendChild(top);

        if (item.value) {
          const valEl = document.createElement("div");
          valEl.className = "review-value";
          valEl.textContent = item.value;
          card.appendChild(valEl);
        }

        if (item.quote) {
          const quoteEl = document.createElement("span");
          quoteEl.className = "quote-chip";
          quoteEl.textContent = `"${item.quote}"`;
          card.appendChild(quoteEl);
        }

        if (item.reason) {
          const reasonEl = document.createElement("p");
          reasonEl.className = "review-reason";
          reasonEl.textContent = item.reason;
          card.appendChild(reasonEl);
        }

        list.appendChild(card);
      });

      section.appendChild(list);
      el.reviewGroups.appendChild(section);
    });
  }

  function renderBriefTab(analysis) {
    el.briefEditor.replaceChildren();

    analysis.brief_fields.forEach((bf) => {
      const row = document.createElement("div");
      row.className = `brief-row ${bf.to_be_confirmed ? "row-tbc" : ""}`;

      const labelCol = document.createElement("div");
      labelCol.className = "brief-label-col";

      const labelText = document.createElement("span");
      labelText.className = "brief-label-text";
      labelText.textContent = bf.brief_label;

      const badge = document.createElement("span");
      badge.className = `status-badge ${badgeClassForStatus(bf.status)}`;
      badge.textContent = statusLabel(bf.status);

      labelCol.append(labelText, badge);

      const input = document.createElement("input");
      input.type = "text";
      const val = state.briefEdits[bf.field] !== undefined ? state.briefEdits[bf.field] : bf.display_value;
      input.value = val;
      input.className = `brief-input ${bf.to_be_confirmed && val.startsWith("To be confirmed") ? "is-tbc" : ""}`;
      input.setAttribute("aria-label", bf.brief_label);

      input.addEventListener("input", () => {
        state.briefEdits[bf.field] = input.value;
        input.classList.toggle("is-tbc", input.value.startsWith("To be confirmed"));
      });

      row.append(labelCol, input);
      el.briefEditor.appendChild(row);
    });

    if (analysis.out_of_scope.length > 0) {
      const oosBox = document.createElement("div");
      oosBox.className = "oos-box";
      const heading = document.createElement("h4");
      heading.textContent = "Confirmed Exclusions (Out of Scope)";
      const ul = document.createElement("ul");
      analysis.out_of_scope.forEach((ex) => {
        const li = document.createElement("li");
        li.textContent = ex;
        ul.appendChild(li);
      });
      oosBox.append(heading, ul);
      el.briefEditor.appendChild(oosBox);
    }
  }

  function formatBriefText(markdown) {
    const analysis = state.analysis;
    if (!analysis) return "";
    const lines = analysis.brief_fields.map((bf) => {
      const val = state.briefEdits[bf.field] !== undefined ? state.briefEdits[bf.field] : bf.display_value;
      return markdown ? `- **${bf.brief_label}:** ${val}` : `${bf.brief_label}: ${val}`;
    });

    if (analysis.out_of_scope.length > 0) {
      lines.push("");
      lines.push(markdown ? "**Confirmed Exclusions (Out of Scope):**" : "Confirmed exclusions (out of scope):");
      analysis.out_of_scope.forEach((ex) => lines.push(`- ${ex}`));
    }

    return markdown ? `# Project Brief Draft\n\n${lines.join("\n")}` : lines.join("\n");
  }

  function renderChecklistTab() {
    el.checklistContainer.replaceChildren();
    el.counts.checklist.textContent = String(state.checklistState.length);

    const sections = [
      {
        key: "confirmed_scope",
        title: "Confirmed Deliverables & Scope",
        empty: "No confirmed deliverables yet — confirm scope items with the client first.",
      },
      {
        key: "confirm_with_client",
        title: "Confirm with Client Before Starting",
        empty: "Everything is confirmed — ready to kick off!",
      },
    ];

    sections.forEach((sec) => {
      const wrapper = document.createElement("div");
      wrapper.className = "checklist-section";

      const h4 = document.createElement("h4");
      h4.textContent = sec.title;
      wrapper.appendChild(h4);

      const items = state.checklistState.filter((c) => c.section === sec.key);
      if (items.length === 0) {
        const empty = document.createElement("div");
        empty.className = "empty-note";
        empty.textContent = sec.empty;
        wrapper.appendChild(empty);
        el.checklistContainer.appendChild(wrapper);
        return;
      }

      const list = document.createElement("div");
      list.className = "checklist-items";

      items.forEach((chk) => {
        const row = document.createElement("div");
        row.className = `checklist-row ${chk.checked ? "is-checked" : ""}`;

        const box = document.createElement("input");
        box.type = "checkbox";
        box.checked = chk.checked;
        box.addEventListener("change", () => {
          chk.checked = box.checked;
          row.classList.toggle("is-checked", chk.checked);
        });

        const txt = document.createElement("input");
        txt.type = "text";
        txt.className = "checklist-text-input";
        txt.value = chk.text;
        txt.addEventListener("input", () => {
          chk.text = txt.value;
        });

        row.append(box, txt);
        list.appendChild(row);
      });

      wrapper.appendChild(list);
      el.checklistContainer.appendChild(wrapper);
    });
  }

  function formatChecklistText() {
    const confirmed = state.checklistState.filter((c) => c.section === "confirmed_scope");
    const toConfirm = state.checklistState.filter((c) => c.section === "confirm_with_client");
    const lines = [];
    if (confirmed.length > 0) {
      lines.push("Confirmed Deliverables & Scope:");
      confirmed.forEach((c) => lines.push(`[${c.checked ? "x" : " "}] ${c.text}`));
      lines.push("");
    }
    if (toConfirm.length > 0) {
      lines.push("Confirm with Client Before Starting:");
      toConfirm.forEach((c) => lines.push(`[${c.checked ? "x" : " "}] ${c.text}`));
    }
    return lines.join("\n").trim();
  }

  function renderQuestionsTab() {
    el.questionsContainer.replaceChildren();
    el.counts.questions.textContent = String(state.questionsState.length);

    if (state.questionsState.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-note";
      empty.textContent = "All 11 brief fields are confirmed — no client follow-up questions needed!";
      el.questionsContainer.appendChild(empty);
      return;
    }

    const list = document.createElement("div");
    list.className = "question-list";

    state.questionsState.forEach((q, idx) => {
      const card = document.createElement("div");
      card.className = `question-card ${q.included ? "" : "excluded"}`;

      const head = document.createElement("div");
      head.className = "question-head";

      const left = document.createElement("div");
      left.className = "question-head-left";

      const includeToggle = document.createElement("input");
      includeToggle.type = "checkbox";
      includeToggle.checked = q.included;
      includeToggle.title = "Include this question when copying";
      includeToggle.addEventListener("change", () => {
        q.included = includeToggle.checked;
        card.classList.toggle("excluded", !q.included);
      });

      const num = document.createElement("span");
      num.className = "priority-num";
      num.textContent = String(idx + 1);

      const fieldTag = document.createElement("span");
      fieldTag.className = "field-tag";
      fieldTag.textContent = q.field_label;

      const tierTag = document.createElement("span");
      tierTag.className = "tier-tag";
      tierTag.textContent = q.tier;

      const statusBadge = document.createElement("span");
      statusBadge.className = `status-badge ${badgeClassForStatus(q.status)}`;
      statusBadge.textContent = statusLabel(q.status);

      left.append(includeToggle, num, fieldTag, tierTag, statusBadge);
      head.appendChild(left);

      if (q.quote) {
        const quoteChip = document.createElement("span");
        quoteChip.className = "quote-chip";
        quoteChip.textContent = `Trigger: "${q.quote}"`;
        head.appendChild(quoteChip);
      }

      const textarea = document.createElement("textarea");
      textarea.className = "question-textarea";
      textarea.rows = 2;
      textarea.value = q.question;
      textarea.addEventListener("input", () => {
        q.question = textarea.value;
      });

      card.append(head, textarea);
      list.appendChild(card);
    });

    el.questionsContainer.appendChild(list);
  }

  function formatQuestionsText(asMessage) {
    const active = state.questionsState.filter((q) => q.included && q.question.trim());
    const numbered = active.map((q, idx) => `${idx + 1}. ${q.question.trim()}`).join("\n");
    if (!asMessage) return numbered;

    return [
      "Hi there,",
      "",
      "Thanks for sending this over! Before I lock in the project brief and timeline, could you confirm these quick details?",
      "",
      numbered,
      "",
      "Once you reply with these answers, I'll finalize the scope and next steps.",
    ].join("\n");
  }

  function renderDiffTab() {
    const diff = state.replyResult;
    if (!diff) {
      el.tabBtnDiff.classList.add("hidden");
      return;
    }

    el.tabBtnDiff.classList.remove("hidden");
    const changedFields = diff.field_changes.filter((fc) => fc.changed);
    el.counts.diff.textContent = String(changedFields.length);

    el.diffSummaryBanner.textContent =
      `${diff.resolved_count} field${diff.resolved_count === 1 ? "" : "s"} newly confirmed · ` +
      `${diff.still_open_count} still need confirmation`;

    el.diffContainer.replaceChildren();
    const onlyChanged = el.diffOnlyChangedCheckbox.checked;
    const rows = onlyChanged ? changedFields : diff.field_changes;

    if (rows.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-note";
      empty.textContent = "The client reply didn't resolve or change any new brief fields.";
      el.diffContainer.appendChild(empty);
      return;
    }

    const list = document.createElement("div");
    list.className = "diff-list";

    rows.forEach((fc) => {
      const card = document.createElement("div");
      card.className = `diff-card ${fc.changed ? "changed" : ""}`;

      const head = document.createElement("div");
      head.className = "diff-head";

      const title = document.createElement("span");
      title.className = "field-tag";
      title.textContent = fc.field_label;

      const transitions = document.createElement("div");
      transitions.className = "diff-transitions";

      const bBadge = document.createElement("span");
      bBadge.className = `status-badge ${badgeClassForStatus(fc.before_status)}`;
      bBadge.textContent = statusLabel(fc.before_status);

      const arrow = document.createElement("span");
      arrow.textContent = "→";
      arrow.className = "muted";

      const aBadge = document.createElement("span");
      aBadge.className = `status-badge ${badgeClassForStatus(fc.after_status)}`;
      aBadge.textContent = statusLabel(fc.after_status);

      transitions.append(bBadge, arrow, aBadge);
      head.append(title, transitions);

      const compare = document.createElement("div");
      compare.className = "diff-compare";

      const bBox = document.createElement("div");
      bBox.className = "diff-box diff-before";
      const bLbl = document.createElement("span");
      bLbl.className = "diff-box-label";
      bLbl.textContent = "Before";
      bBox.append(bLbl, document.createTextNode(fc.before_display));

      const aBox = document.createElement("div");
      aBox.className = "diff-box diff-after";
      const aLbl = document.createElement("span");
      aLbl.className = "diff-box-label";
      aLbl.textContent = "After";
      aBox.append(aLbl, document.createTextNode(fc.after_display));

      compare.append(bBox, aBox);
      card.append(head, compare);

      if (fc.new_quotes.length > 0) {
        const qWrap = document.createElement("div");
        qWrap.className = "review-reason";
        qWrap.textContent = `Quoted from reply: ${fc.new_quotes.map((q) => `"${q}"`).join(", ")}`;
        card.appendChild(qWrap);
      }

      list.appendChild(card);
    });

    el.diffContainer.appendChild(list);
  }

  function hydrateAnalysis(analysis, preserveReply) {
    state.analysis = analysis;
    state.briefEdits = {};
    state.checklistState = analysis.checklist.map((item) => ({ ...item }));
    state.questionsState = analysis.questions.map((q) => ({ ...q, included: true }));

    if (!preserveReply) {
      state.replyResult = null;
      el.replyHighlightedWrap.classList.add("hidden");
      el.clearReplyBtn.classList.add("hidden");
      el.tabBtnDiff.classList.add("hidden");
      if (state.activeTab === "diff") switchTab("review");
    }

    el.inputSection.classList.add("hidden");
    el.workspaceSection.classList.remove("hidden");

    updateHeaderStatus(analysis);
    renderToolbarAndCounts(analysis);
    renderHighlightedText(
      el.originalHighlighted,
      analysis.original_text,
      analysis.items,
      analysis.vague_terms,
      "original"
    );
    renderReviewTab(analysis);
    renderBriefTab(analysis);
    renderChecklistTab();
    renderQuestionsTab();
    renderDiffTab();
  }

  async function runAnalyze() {
    const text = el.requestInput.value;
    if (!text.trim()) {
      showError("Please paste a client request first.");
      return;
    }

    showError("");
    el.analyzeBtn.disabled = true;
    el.analyzeBtn.textContent = "Analyzing...";

    try {
      const resp = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text,
          use_ai: el.useAiCheckbox.checked,
        }),
      });
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.detail || "Unable to analyze request.");
      }
      const data = await resp.json();
      hydrateAnalysis(data, false);
    } catch (err) {
      showError(err.message || "Analysis failed.");
    } finally {
      el.analyzeBtn.disabled = false;
      el.analyzeBtn.textContent = "Generate Draft Brief";
    }
  }

  async function runReplyUpdate() {
    if (!state.analysis) return;
    const replyText = el.replyInput.value;
    if (!replyText.trim()) {
      showToast("Paste the client's reply text first.");
      return;
    }

    el.applyReplyBtn.disabled = true;
    el.applyReplyBtn.textContent = "Updating...";

    try {
      const resp = await fetch("/api/reply-update", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          original_text: state.analysis.original_text,
          reply_text: replyText,
          use_ai: el.useAiCheckbox.checked,
        }),
      });
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.detail || "Could not apply client reply.");
      }
      const data = await resp.json();
      state.replyResult = data;
      hydrateAnalysis(data.after, true);

      el.replyHighlightedWrap.classList.remove("hidden");
      el.clearReplyBtn.classList.remove("hidden");
      el.replyStatsLabel.textContent = `${data.resolved_count} resolved`;
      renderHighlightedText(
        el.replyHighlighted,
        data.reply_text,
        data.after.items,
        data.reply_vague_terms,
        "reply"
      );

      switchTab("diff");
      showToast(`Brief updated: ${data.resolved_count} field(s) newly confirmed`);
    } catch (err) {
      showToast(err.message || "Update failed.");
    } finally {
      el.applyReplyBtn.disabled = false;
      el.applyReplyBtn.textContent = "Apply Client Reply";
    }
  }

  function resetReply() {
    el.replyInput.value = "";
    state.replyResult = null;
    runAnalyze();
  }

  async function init() {
    try {
      const [healthRes, samplesRes] = await Promise.all([
        fetch("/api/health"),
        fetch("/api/samples"),
      ]);
      if (healthRes.ok) {
        const health = await healthRes.json();
        state.aiAvailable = Boolean(health.ai_available);
        el.useAiCheckbox.disabled = !state.aiAvailable;
        el.aiToggleWrap.classList.toggle("disabled", !state.aiAvailable);
        el.aiToggleLabel.textContent = state.aiAvailable
          ? "AI Assist (optional)"
          : "AI Assist (no key — offline mode)";
        updateHeaderStatus(null);
      }
      if (samplesRes.ok) {
        const payload = await samplesRes.json();
        state.samples = payload.samples || [];
        state.samples.forEach((sample) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "sample-chip";
          btn.textContent = sample.label;
          btn.title = sample.description;
          btn.addEventListener("click", () => {
            state.activeSampleId = sample.id;
            el.requestInput.value = sample.text;
            el.charCount.textContent = `${sample.text.length} characters`;
            el.replyInput.value = "";
            el.fillSampleReplyBtn.classList.toggle("hidden", !sample.suggested_reply);
            showError("");
          });
          el.sampleBar.appendChild(btn);
        });
      }
    } catch {
      // Offline fallback UI remains usable.
    }
  }

  // Event Listeners
  el.requestInput.addEventListener("input", () => {
    el.charCount.textContent = `${el.requestInput.value.length} characters`;
    state.activeSampleId = null;
    el.fillSampleReplyBtn.classList.add("hidden");
  });

  el.requestInput.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      runAnalyze();
    }
  });

  el.clearBtn.addEventListener("click", () => {
    el.requestInput.value = "";
    el.charCount.textContent = "0 characters";
    state.activeSampleId = null;
    showError("");
  });

  el.analyzeBtn.addEventListener("click", runAnalyze);

  el.editOriginalBtn.addEventListener("click", () => {
    el.inputSection.classList.remove("hidden");
    el.requestInput.focus();
  });

  el.newRequestBtn.addEventListener("click", () => {
    state.analysis = null;
    state.replyResult = null;
    el.requestInput.value = "";
    el.replyInput.value = "";
    el.charCount.textContent = "0 characters";
    el.workspaceSection.classList.add("hidden");
    el.inputSection.classList.remove("hidden");
    updateHeaderStatus(null);
    el.requestInput.focus();
  });

  el.fillSampleReplyBtn.addEventListener("click", () => {
    const sample = state.samples.find((s) => s.id === state.activeSampleId);
    if (sample && sample.suggested_reply) {
      el.replyInput.value = sample.suggested_reply;
    }
  });

  el.applyReplyBtn.addEventListener("click", runReplyUpdate);
  el.clearReplyBtn.addEventListener("click", resetReply);

  el.tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  el.resetBriefBtn.addEventListener("click", () => {
    state.briefEdits = {};
    if (state.analysis) renderBriefTab(state.analysis);
    showToast("Brief reset to grounded draft");
  });

  el.copyBriefBtn.addEventListener("click", () => {
    copyToClipboard(formatBriefText(false), "Brief copied to clipboard");
  });

  el.copyBriefMdBtn.addEventListener("click", () => {
    copyToClipboard(formatBriefText(true), "Markdown brief copied");
  });

  el.copyChecklistBtn.addEventListener("click", () => {
    copyToClipboard(formatChecklistText(), "Checklist copied to clipboard");
  });

  el.addChecklistForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const txt = el.newChecklistInput.value.trim();
    if (!txt) return;
    state.checklistState.push({
      id: `custom_${Date.now()}`,
      section: el.newChecklistSection.value,
      field: "features",
      text: txt,
      checked: false,
      quote: null,
    });
    el.newChecklistInput.value = "";
    renderChecklistTab();
  });

  el.copyQuestionsRawBtn.addEventListener("click", () => {
    copyToClipboard(formatQuestionsText(false), "Questions copied to clipboard");
  });

  el.copyQuestionsMsgBtn.addEventListener("click", () => {
    copyToClipboard(
      formatQuestionsText(el.wrapMessageCheckbox.checked),
      "Client message copied to clipboard"
    );
  });

  el.diffOnlyChangedCheckbox.addEventListener("change", renderDiffTab);

  init();
})();
