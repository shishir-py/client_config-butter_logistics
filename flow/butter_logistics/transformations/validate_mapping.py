function execute() {
  const missingMandatoryFields = [];
  const result = payload.result || [];
  result.forEach((data, index) => {
    const missingFields = [];
    missingMandatoryFields.push(...missingFields);
    result[index].mandatory_missing_fields = missingFields;
    result[index].mandatory_fields = [];
    result[index].mandatory_missing = !!missingFields.length;

  })
  const getSerialId = () => {
    let date = new Date();
    let year = date.getFullYear();
    let month = `0${date.getMonth() + 1}`;
    let day = `0${date.getDate()}`;
    const getRandomNumber = () => {
      return parseInt(Math.random() * 10);
    };
    let result = `8${year}${month.slice(-2)}${day.slice(-2)}`;
    _.times(8, (i) => {
      result += getRandomNumber();
    });
    return result;
  }

  return {
    result: result.map((data) => ({
      ...data,
      extracted_data: {
        ...data.extracted_data,
        serial_id: getSerialId(),
        booking_number: (_.get(data, 'extracted_data.booking_number') || '').replace(/ /g, ""),
        file_id: (_.get(data, 'extracted_data.file_id') || '').replace(/ /g, ""),
      }
    })),
    error: missingMandatoryFields.length ? 'true' : 'false',
    message: missingMandatoryFields.length ? `Mandatory missing fields - ${_.uniq(missingMandatoryFields).join(', ')}.` : ''
  };
}
