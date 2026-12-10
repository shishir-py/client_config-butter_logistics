function getReorderPayloadWithConfidence() {
    let requests = _.get(payload, "request.data");
    const responses = _.get(payload, "response.results");

    let extractEmail = _.get(payload, 'extract_email', {});
    let emailResult = _.get(extractEmail, 'result', []);
    emailResult = emailResult.map((item) => {
        return {
            ...item,
            actual_file_name: item.file_name.split('.')[0],
        };
    });

    requests = getOriginalReq();

    function getOriginalReq() {
        requests = requests.map((req) => {
            let fileName = _.get(req, 'file_name', '');
            let actualFileName = fileName.split('.')[0];
            let originalJson = _.find(emailResult, { actual_file_name: actualFileName });
            let originalFileUrl = _.get(originalJson, 'file_url', '');
            let originalFileName = _.get(originalJson, 'file_name', '');
            if (originalFileName.endsWith('xls') || originalFileName.endsWith('xlsx')) {
                return { ...req, file_name: originalFileName, file_url: originalFileUrl };
            }
            return req;
        });
        return requests;
    }

    const pairsBySha = {};

    _.forEach(_.zip(requests, responses), ([request, response]) => {
        const sha = request.sha256;
        const identifier = request?.identifier ?? "";
        const isHighTemp = identifier.endsWith("high_temp");
        const tempGroup = isHighTemp ? "high_temp" : "low_temp";

        if (!pairsBySha[sha]) {
            pairsBySha[sha] = { high_temp: [], low_temp: [] };
        }

        pairsBySha[sha][tempGroup].push({ request, response });
    });

    const pageVotes = {};

    const collectVotes = (sha, items, tempLabel) => {
        _.forEach(items, ({ response }) => {
            _.forEach(response?.response || [], (resp) => {
                const docType = resp.document_type;

                for (let page = resp.pages?.from; page &lt;= resp.pages?.to; page++) {
                    if (!pageVotes[sha]) pageVotes[sha] = {};
                    if (!pageVotes[sha][page]) pageVotes[sha][page] = { votes: {}, detailedVotes: {} };

                    const pv = pageVotes[sha][page];

                    if (!pv.votes[docType]) {
                        pv.votes[docType] = 0;
                        pv.detailedVotes[docType] = { high_temp: 0, low_temp: 0 };
                    }

                    pv.votes[docType] += 1;
                    pv.detailedVotes[docType][tempLabel] += 1;
                }
            });
        });
    };

    _.forEach(pairsBySha, (groups, sha) => {
        collectVotes(sha, groups.high_temp, "high_temp");
        collectVotes(sha, groups.low_temp, "low_temp");
    });

    const resolvedPages = {};

    _.forEach(pageVotes, (pages, sha) => {
        resolvedPages[sha] = {};

        _.forEach(pages, (pv, page) => {
            const totalVotes = _.sum(_.values(pv.votes));
            const sorted = _.orderBy(_.toPairs(pv.votes), ([, c]) => c, ["desc"]);
            const topCount = sorted[0][1];
            const tied = sorted.filter(([, c]) => c === topCount).map(([t]) => t);

            resolvedPages[sha][page] = {
                document_type: tied.length === 1 ? tied[0] : _.min(tied),
                confidence: totalVotes > 0 ? _.round(topCount / totalVotes, 4) : 0,
                tiebreaker_applied: tied.length > 1,
                total_votes: totalVotes,
                vote_breakdown: { ...pv.votes },
                detailed_vote_breakdown: _.mapValues(pv.detailedVotes, (d) => ({
                    total: d.high_temp + d.low_temp,
                    high_temp: d.high_temp,
                    low_temp: d.low_temp
                }))
            };
        });
    });

    const buildSegments = (sha) => {
        const pages = _.sortBy(_.keys(resolvedPages[sha]).map(Number));
        const segments = [];
        let current = null;

        _.forEach(pages, (page) => {
            const rp = resolvedPages[sha][page];

            if (current && current.document_type === rp.document_type) {
                current.pages.to = page;
                current.total_votes += rp.total_votes;
                current.tiebreaker_applied = current.tiebreaker_applied || rp.tiebreaker_applied;
                current.confidence = _.round(Math.min(current.confidence, rp.confidence), 4);

                _.forEach(rp.vote_breakdown, (count, docType) => {
                    current.vote_breakdown[docType] = (current.vote_breakdown[docType] ?? 0) + count;
                });

                _.forEach(rp.detailed_vote_breakdown, (detail, docType) => {
                    if (!current.detailed_vote_breakdown[docType]) {
                        current.detailed_vote_breakdown[docType] = { total: 0, high_temp: 0, low_temp: 0 };
                    }
                    current.detailed_vote_breakdown[docType].total += detail.total;
                    current.detailed_vote_breakdown[docType].high_temp += detail.high_temp;
                    current.detailed_vote_breakdown[docType].low_temp += detail.low_temp;
                });
            } else {
                if (current) segments.push(current);
                current = {
                    pages: { from: page, to: page },
                    document_type: rp.document_type,
                    confidence: rp.confidence,
                    tiebreaker_applied: rp.tiebreaker_applied,
                    total_votes: rp.total_votes,
                    vote_breakdown: { ...rp.vote_breakdown },
                    detailed_vote_breakdown: _.cloneDeep(rp.detailed_vote_breakdown)
                };
            }
        });

        if (current) segments.push(current);
        return segments;
    };

    const checked = new Set();
    const reorderPayload = [];

    _.forEach(requests, (request) => {
        const sha = request.sha256;
        if (checked.has(sha)) return;
        checked.add(sha);

        if (!resolvedPages[sha]) return;

        const segments = buildSegments(sha);

        const fileTotalVotes = _.sumBy(segments, (s) => s.total_votes);
        const fileConfidence = _.round(_.minBy(segments, (s) => s.confidence).confidence, 4);
        const fileTiebreakerApplied = _.some(segments, (s) => s.tiebreaker_applied);

        const fileVoteBreakdown = {};
        const fileDetailedVoteBreakdown = {};

        _.forEach(segments, (seg) => {
            _.forEach(seg.vote_breakdown, (count, docType) => {
                fileVoteBreakdown[docType] = (fileVoteBreakdown[docType] ?? 0) + count;
            });

            _.forEach(seg.detailed_vote_breakdown, (detail, docType) => {
                if (!fileDetailedVoteBreakdown[docType]) {
                    fileDetailedVoteBreakdown[docType] = { total: 0, high_temp: 0, low_temp: 0 };
                }
                fileDetailedVoteBreakdown[docType].total += detail.total;
                fileDetailedVoteBreakdown[docType].high_temp += detail.high_temp;
                fileDetailedVoteBreakdown[docType].low_temp += detail.low_temp;
            });
        });

        reorderPayload.push({
            file_name: request.file_name,
            file_url: request.file_url,
            sha256: sha,
            reorder_as: _.map(segments, (seg) => ({
                file_type: seg.document_type,
                page_order: _.range(seg.pages.from - 1, seg.pages.to),
                confidence: seg.confidence,
                total_votes: seg.total_votes,
                vote_breakdown: seg.vote_breakdown
            })),
            confidence_before_tiebreaker: fileConfidence,
            confidence_after_tiebreaker: fileConfidence,
            tiebreaker_applied: fileTiebreakerApplied,
            total_votes: fileTotalVotes,
            vote_breakdown: fileVoteBreakdown,
            detailed_vote_breakdown: fileDetailedVoteBreakdown,
            is_splittable: true
        });
    });

    return {
        error: false,
        data: reorderPayload
    };
}
