function split() {
  function getCleanUrl(url = '') {
    return url.split('?')[0];
  }
  function normalizeFileName(fileName = '') {
    return fileName
      .toLowerCase()
      .replace(/\\\\.[^.]+$/, '')
      .replace(/[^a-z0-9]/g, ''); }

    let generated = _.get(data, 'generated', {});
    let extractEmail = _.get(generated, 'extract_email.result', []);
    let pageCount = _.get(generated, 'get_page_count.all_files', []);
    const deriveResults = _.get(generated, 'derive_index_confidence.data', []);
    const splitResults = _.get(generated, 'old_split_doc.result', []);
    let emailResult = extractEmail.map((item) => {
      return {
        ...item,
        actual_file_name: item.file_name.split('.')[0],
      };
    });
    const deriveMap = _.keyBy( deriveResults, item => getCleanUrl(_.get(item, 'file_url', '')) );
    const splitMap  = {};
    splitResults.forEach(result => {
      const file = _.get(result, 'all_files.0');
      if (!file) return;
      const originalUrl = _.get(file, 'original_file_url') || _.get(file, 'file_url', '');
      const urlKey = getCleanUrl(originalUrl);
      if (!splitMap[urlKey]) {
        const targetedName = _.get(file, 'original_filename') || _.get(file, 'file_name', '');
        splitMap[urlKey] = {
          file_name: targetedName,
          file_url: _.get(file, 'file_url', ''),
          is_splittable: true,
          reorder_as: []
        };
      }
      splitMap[urlKey].reorder_as.push({
        file_type: _.get(file, 'file_type', 'other'),
        page_order: _.get(file, 'page_order', []),
        confidence: _.get(file, 'average_confidence_score', 1),
      });
    });
    let result = pageCount.map((file) => { const urlKey = getCleanUrl(_.get(file, 'file_url', '')); let item = splitMap[urlKey] || deriveMap[urlKey]; if (!item) return null; let totalPage = _.get(file, 'page_count', 0); let fileName = _.get(item, 'file_name', ''); let fileUrl = _.get(item, 'file_url', ''); let reOrder = _.get(item, 'reorder_as', []); let reOrderLen = reOrder.length; let reOrderCopy = [...reOrder]; let actualFileName = fileName.split('.')[0]; let originalJson = _.find(emailResult, { actual_file_name: actualFileName }); let originalFileName = _.get(originalJson, 'file_name', ''); for (let i = reOrderLen - 1; i >= 0; i--) { let pageOrder = reOrder[i].page_order; let pageOrderLen = pageOrder.length; if (pageOrder[0] >= totalPage) { reOrderCopy = reOrderCopy.slice(0, i); continue; } if (pageOrder[pageOrderLen - 1] >= totalPage) { let diff = Math.abs(pageOrder[pageOrderLen - 1] + 1 - totalPage); pageOrder = pageOrder.slice(0, pageOrderLen - diff); reOrderCopy[i] = { ...reOrderCopy[i], page_order: pageOrder, }; } } if (originalFileName.endsWith('.xlsx') || originalFileName.endsWith('.xls')) { const reOrderData = { ...reOrderCopy[0], page_order: [0], }; reOrderCopy = [reOrderData]; } return { file_name: fileName, file_url: fileUrl, is_splittable: true, reorder_as: reOrderCopy, }; }).filter(Boolean); return result; }
