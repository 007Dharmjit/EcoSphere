/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

/**
 * EcoSphere ESG dashboard — a read-only OWL client action.
 * It fetches every figure in one call to esg.dashboard.get_data() (defined in
 * the core `ecosphere` addon) and never writes business data itself.
 */
export class EsgDashboard extends Component {
    static template = "ecosphere_dashboard.EsgDashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ data: null, loading: true });
        onWillStart(() => this.load());
    }

    async load() {
        this.state.loading = true;
        this.state.data = await this.orm.call("esg.dashboard", "get_data", []);
        this.state.loading = false;
    }

    async recompute() {
        // Public @api.model method (RPC rejects underscore-prefixed names, and an
        // instance method would need record ids passed as the first arg).
        await this.orm.call("esg.department.score", "action_recompute_scores_ui", []);
        await this.load();
    }

    // --- SVG donut gauge helpers (radius 52) ---
    get circumference() {
        return 2 * Math.PI * 52;
    }
    gaugeOffset(score) {
        return this.circumference * (1 - (score || 0) / 100);
    }
    scoreColor(score) {
        if (score >= 75) {
            return "#2e7d32";
        } else if (score >= 50) {
            return "#f9a825";
        }
        return "#c62828";
    }

    openScores() {
        this.action.doAction("ecosphere.action_esg_department_score");
    }
    openIssues() {
        this.action.doAction("ecosphere.action_esg_compliance_issue");
    }
    openChallenges() {
        this.action.doAction("ecosphere.action_esg_challenge");
    }
}

registry.category("actions").add("esg_dashboard", EsgDashboard);
