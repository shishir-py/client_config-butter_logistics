function execute() {
    var pt = _.get(data, 'config.product_type.value', '');
    var path = pt + '/aai';
    return _.get(data, 'generated.extract_email.result').map(item => ({
        ...item,
        identifier: path,
        override_identifier: path
    }));
}
