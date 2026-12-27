import {writeFileSync} from "node:fs";
import {join} from "node:path";
const root=join(import.meta.dirname,"..");
const flow={title:"Talking Head",columns:["Setup","Cut","Opening","Full edit","Master","Harvest"],
lanes:[{id:"editor",label:"Agent"},{id:"creator",label:"You"}],
stages:[
["setup","Choose preferences","Choose Clean cut or Free range and the way you like to speak.", "creator"],
["takes","Select attempts","Check transcript against speech, eye contact and pauses.", "editor"],
["opening","Approve opening","Review the first thought on its own board. Revisions pause again.","creator"],
["full","Approve full edit","Play the whole preview before authorising export.","creator"],
["master","Render master","Rebuild from the originals and compare the picture.","editor"],
["harvest","Remember changes","Confirm what carries forward.","creator"]
].map(([id,label,summary,lane],col)=>({id,label,summary,lane,col}))};
export function renderIndex(map) {
	const { flow, clusters } = map;
	const out = ["# Project map", "", "Open [your video history](Map.html) to review earlier rounds.", ""];
	for (const stage of flow.stages) out.push(`- ${stage.col} ${flow.columns[stage.col]} · **${stage.label}** \`${stage.id}\` (${flow.lanes.find((lane) => lane.id === stage.lane).label}): ${stage.summary}${stage.uses?.length ? ` Uses ${stage.uses.map((use) => `\`${use}\``).join(", ")}.` : ""}`);
	for (const cluster of clusters) {
		out.push("", `## ${cluster.label}`, "");
		for (const node of cluster.nodes) {
			const where = [].concat(node.source ?? []).map(({ file, line }) => `${file}:${line}`).join(", ");
			out.push(`- \`${node.label}\`${node.syntax ? `: \`${node.syntax}\`` : ""}${where ? ` · ${where}` : ""}`);
		}
	}
	return `${out.join("\n")}\n`;
}


writeFileSync(join(root,"Workflow.md"),renderIndex({flow,clusters:[]}));
