from django.db import models


class Tblcustomer(models.Model):
    customerid = models.AutoField(db_column='CustomerID', primary_key=True)
    custno = models.CharField(db_column='CustNo', max_length=20, db_collation='Arabic_CI_AS')
    custname = models.CharField(db_column='CustName', max_length=100, db_collation='Arabic_CI_AS')
    address = models.CharField(db_column='Address', max_length=250, db_collation='Arabic_CI_AS', blank=True, null=True)
    phone = models.CharField(db_column='Phone', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    mobile = models.CharField(db_column='Mobile', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    faxno = models.CharField(db_column='FaxNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    status = models.CharField(db_column='Status', max_length=1, db_collation='Arabic_CI_AS')
    salestatus = models.SmallIntegerField(db_column='SaleStatus')
    eshterakno = models.CharField(db_column='EshterakNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    credit = models.DecimalField(db_column='Credit', max_digits=18, decimal_places=0)
    companyname = models.CharField(db_column='CompanyName', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    economno = models.CharField(db_column='EconomNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    registno = models.CharField(db_column='RegistNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    postcode = models.CharField(db_column='PostCode', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    email = models.CharField(db_column='Email', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    website = models.CharField(db_column='WebSite', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    custdesc = models.CharField(db_column='CustDesc', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    citytelcode = models.CharField(db_column='CityTelCode', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    creditchkd = models.DecimalField(db_column='CreditChkd', max_digits=18, decimal_places=0, blank=True, null=True)
    semat = models.CharField(db_column='Semat', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    usercount = models.IntegerField(db_column='UserCount', blank=True, null=True)
    callstatus = models.SmallIntegerField(db_column='CallStatus', blank=True, null=True)
    ranking = models.SmallIntegerField(db_column='Ranking', blank=True, null=True)
    callwithemailsend = models.BooleanField(db_column='CallWithEmailSend', blank=True, null=True)
    callwithtel = models.BooleanField(db_column='CallWithTel', blank=True, null=True)
    callwithfax = models.BooleanField(db_column='CallWithFax', blank=True, null=True)
    callwithletter = models.BooleanField(db_column='CallWithLetter', blank=True, null=True)
    custtypecode = models.SmallIntegerField(db_column='CustTypeCode', blank=True, null=True)
    createdby = models.CharField(db_column='CreatedBy', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    createddate = models.CharField(db_column='CreatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    lastupdatedby = models.CharField(db_column='LastUpdatedBy', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    lastupdateddate = models.CharField(db_column='LastUpdatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    uid = models.CharField(db_column='uID', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gcampainid = models.CharField(db_column='GCampainID', max_length=36, blank=True, null=True)
    gknowmodeid = models.CharField(db_column='GKnowModeID', max_length=36, blank=True, null=True)
    gcrmindustryid = models.CharField(db_column='GCrmIndustryID', max_length=36, blank=True, null=True)
    gprovinceid = models.CharField(db_column='GProvinceID', max_length=36, blank=True, null=True)
    gcityid = models.CharField(db_column='GCityID', max_length=36, blank=True, null=True)
    gsubdetailid = models.CharField(db_column='GSubDetailID', max_length=36, blank=True, null=True)
    gcustomerid = models.CharField(db_column='GCustomerID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    nationalid = models.CharField(db_column='NationalID', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    geshteraktypeid = models.CharField(db_column='GEshterakTypeID', max_length=36, blank=True, null=True)
    prename = models.CharField(db_column='PreName', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    grouteid = models.CharField(db_column='GRouteID', max_length=36, blank=True, null=True)
    gareageoghrafiid = models.CharField(db_column='GAreaGeoghrafiID', max_length=36, blank=True, null=True)
    birthdate = models.CharField(db_column='BirthDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    sentstatuscode = models.IntegerField(db_column='SentStatusCode', blank=True, null=True)
    registerdate = models.DateTimeField(db_column='RegisterDate')
    visitpriod = models.IntegerField(db_column='VisitPriod')
    cardno = models.CharField(db_column='CardNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    customertypecode = models.SmallIntegerField(db_column='CustomerTypeCode')
    customertaxtype = models.SmallIntegerField(db_column='CustomerTaxType')
    debit = models.DecimalField(db_column='Debit', max_digits=18, decimal_places=0)
    deletedby = models.CharField(db_column='DeletedBy', max_length=36, blank=True, null=True)
    deleteddate = models.CharField(db_column='DeletedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    customername = models.CharField(db_column='CustomerName', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)
    mobile2 = models.CharField(db_column='Mobile2', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    mobile3 = models.CharField(db_column='Mobile3', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    mobile4 = models.CharField(db_column='Mobile4', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    phone2 = models.CharField(db_column='Phone2', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    phone3 = models.CharField(db_column='Phone3', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tblCustomer'


class Customer2Group(models.Model):
    customer2groupid = models.AutoField(db_column='Customer2GroupID', primary_key=True)
    customergroupid = models.IntegerField(db_column='CustomerGroupID', blank=True, null=True)
    customerid = models.IntegerField(db_column='CustomerID', blank=True, null=True)
    gcustomerid = models.CharField(db_column='GCustomerID', unique=True, max_length=36, blank=True, null=True)
    gcustomergroupid = models.CharField(db_column='GCustomerGroupID', max_length=36, blank=True, null=True)
    gcustomer2groupid = models.CharField(db_column='GCustomer2GroupID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'Customer2Group'


class Customergroup(models.Model):
    customergroupid = models.AutoField(db_column='CustomerGroupID', primary_key=True)
    groupname = models.CharField(db_column='GroupName', max_length=50, db_collation='Arabic_CI_AS')
    gcustomergroupid = models.CharField(db_column='GCustomerGroupID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'CustomerGroup'


class Tblsanadrad(models.Model):
    sanadradid = models.IntegerField(db_column='SanadradID')
    debit = models.DecimalField(db_column='Debit', max_digits=18, decimal_places=0)
    credit = models.DecimalField(db_column='Credit', max_digits=18, decimal_places=0)
    acckind = models.SmallIntegerField(db_column='AccKind')
    serialid = models.IntegerField(db_column='SerialId', blank=True, null=True)
    description = models.CharField(db_column='Description', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    currencyprice = models.DecimalField(db_column='CurrencyPrice', max_digits=26, decimal_places=8, blank=True, null=True)
    currencyrate = models.DecimalField(db_column='CurrencyRate', max_digits=19, decimal_places=4)
    gsanadradid = models.CharField(db_column='GSanadradID', primary_key=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    ggsanadradid = models.CharField(db_column='GGSanadradID', max_length=36)
    gaccid = models.CharField(db_column='GAccID', max_length=36, blank=True, null=True)
    gsanadid = models.ForeignKey('Tblsanad', models.DO_NOTHING, db_column='GSanadID', blank=True, null=True)
    gsubdetailid = models.CharField(db_column='GSubDetailID', max_length=36, blank=True, null=True)
    gsubdetailid5 = models.CharField(db_column='GSubDetailID5', max_length=36, blank=True, null=True)
    gsubdetailid6 = models.CharField(db_column='GSubDetailID6', max_length=36, blank=True, null=True)
    gcurrencytypeid = models.CharField(db_column='GCurrencyTypeID', max_length=36, blank=True, null=True)
    gserialid = models.CharField(db_column='GSerialId', max_length=36, blank=True, null=True)
    gsubdetailidvat = models.CharField(db_column='GSubDetailIDVAT', max_length=36, blank=True, null=True)
    mashmolkind = models.IntegerField(db_column='MashmolKind', blank=True, null=True)
    vatkind = models.IntegerField(db_column='VATKind', blank=True, null=True)
    createdby = models.CharField(db_column='CreatedBy', max_length=36, blank=True, null=True)
    createddate = models.DateTimeField(db_column='CreatedDate', blank=True, null=True)
    tikstatus = models.IntegerField(db_column='TikStatus')
    tikdate = models.DateTimeField(db_column='TikDate', blank=True, null=True)
    tikrahgiri = models.CharField(db_column='TikRahgiri', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    articletypecode = models.IntegerField(db_column='ArticleTypeCode')
    hasduplicate = models.BooleanField(db_column='HasDuplicate')
    taxid = models.CharField(db_column='TaxId', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    taxiddatetime = models.DateTimeField(db_column='TaxIdDateTime', blank=True, null=True)
    taxiduserid = models.CharField(db_column='TaxIdUserId', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tblSanadrad'


class Tblsanad(models.Model):
    sanadid = models.IntegerField(db_column='SanadID')
    sanadno = models.CharField(db_column='SanadNo', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    sanaddate = models.CharField(db_column='SanadDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    sanaddesc = models.CharField(db_column='SanadDesc', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    operkind = models.SmallIntegerField(db_column='OperKind')
    operid = models.IntegerField(db_column='OperID', blank=True, null=True)
    status = models.CharField(db_column='Status', max_length=1, db_collation='Arabic_CI_AS', blank=True, null=True)
    createddate = models.CharField(db_column='CreatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    lastupdateddate = models.CharField(db_column='LastUpdatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    okdate = models.CharField(db_column='OkDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    financialyear = models.IntegerField(db_column='FinancialYear', blank=True, null=True)
    companyyearid = models.IntegerField(db_column='CompanyYearID', blank=True, null=True)
    zamimecount = models.CharField(db_column='ZamimeCount', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    goperid = models.CharField(db_column='GOperID', max_length=36, blank=True, null=True)
    gsanadid = models.CharField(db_column='GSanadID', primary_key=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    createdby = models.CharField(db_column='CreatedBy', max_length=36, blank=True, null=True)
    lastupdatedby = models.CharField(db_column='LastUpdatedBy', max_length=36, blank=True, null=True)
    okby = models.CharField(db_column='OkBy', max_length=36, blank=True, null=True)
    sanadmosalsal = models.IntegerField(db_column='SanadMosalsal')
    sanadnote1 = models.CharField(db_column='SanadNote1', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    sanadnote2 = models.CharField(db_column='SanadNote2', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    sanadnote3 = models.CharField(db_column='SanadNote3', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    sanadtime = models.CharField(db_column='SanadTime', max_length=5, db_collation='Arabic_CI_AS')
    ismerge = models.BooleanField(db_column='IsMerge')
    deletedby = models.CharField(db_column='DeletedBy', max_length=36, blank=True, null=True)
    deleteddate = models.CharField(db_column='DeletedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    taxid = models.CharField(db_column='TaxID', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tblSanad'
        unique_together = (('sanadno', 'financialyear'),)


class Salerequestmaster(models.Model):
    # 1. Change to AutoField with primary_key=True (This is an IDENTITY column in SQL Server)
    salerequestmasterid = models.AutoField(db_column='SaleRequestMasterID', primary_key=True)
    salerequestno = models.CharField(db_column='SaleRequestNo', max_length=50, db_collation='Arabic_CI_AS')
    salerequestdate = models.CharField(db_column='SaleRequestDate', max_length=10, db_collation='Arabic_CI_AS')
    receipttypecode = models.SmallIntegerField(db_column='ReceiptTypeCode', blank=True, null=True)
    salerequeststatuscode = models.SmallIntegerField(db_column='SaleRequestStatusCode')
    typesalecode = models.SmallIntegerField(db_column='TypeSaleCode', blank=True, null=True)
    transferlocationcode = models.SmallIntegerField(db_column='TransferLocationCode', blank=True, null=True)
    visitorid = models.IntegerField(db_column='VisitorID', blank=True, null=True)
    accyear = models.IntegerField(db_column='AccYear')
    userid = models.IntegerField(db_column='UserId', blank=True, null=True)
    descriptions = models.CharField(db_column='Descriptions', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)
    
    # 2. Remove primary_key=True from gsalerequestmasterid (it is a standard GUID)
    gsalerequestmasterid = models.CharField(db_column='GSaleRequestMasterID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    totalsumefect = models.SmallIntegerField(db_column='TotalSumEfect', blank=True, null=True)
    creditduration = models.IntegerField(db_column='CreditDuration', blank=True, null=True)
    createddate = models.CharField(db_column='CreatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    lastupdateddate = models.CharField(db_column='LastUpdatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    okdate = models.CharField(db_column='OkDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    atfno = models.CharField(db_column='AtfNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    ispersonal = models.BooleanField(db_column='IsPersonal', blank=True, null=True)
    gbranchid = models.CharField(db_column='GBranchID', max_length=36, blank=True, null=True)
    gcustomerid = models.CharField(db_column='GCustomerID', max_length=36, blank=True, null=True)
    gcreatedby = models.CharField(db_column='GCreatedBy', max_length=36, blank=True, null=True)
    glastupdatedby = models.CharField(db_column='GLastUpdatedBy', max_length=36, blank=True, null=True)
    gokby = models.CharField(db_column='GOkBy', max_length=36, blank=True, null=True)
    gsubdetailid4 = models.CharField(db_column='GSubDetailID4', max_length=36, blank=True, null=True)
    gsubdetailid5 = models.CharField(db_column='GSubDetailID5', max_length=36, blank=True, null=True)
    salerequestdescript1 = models.CharField(db_column='SaleRequestDescript1', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    salerequestdescript2 = models.CharField(db_column='SaleRequestDescript2', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    salerequestdescript3 = models.CharField(db_column='SaleRequestDescript3', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    salerequestdescript4 = models.CharField(db_column='SaleRequestDescript4', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    salerequestdescript5 = models.CharField(db_column='SaleRequestDescript5', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    salerequesttypecode = models.IntegerField(db_column='SaleRequestTypeCode')
    createdtime = models.CharField(db_column='CreatedTime', max_length=8, db_collation='Arabic_CI_AS', blank=True, null=True)
    gcustvendorid = models.CharField(db_column='GCustVendorID', max_length=36, blank=True, null=True)
    gdistributorid = models.CharField(db_column='GDistributorID', max_length=36, blank=True, null=True)
    gorderstockid = models.CharField(db_column='GOrderStockID', max_length=36, blank=True, null=True)
    lastupdatedtime = models.CharField(db_column='LastUpdatedTime', max_length=8, db_collation='Arabic_CI_AS', blank=True, null=True)
    oktime = models.CharField(db_column='OkTime', max_length=8, db_collation='Arabic_CI_AS', blank=True, null=True)
    requestnumber = models.CharField(db_column='RequestNumber', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    tahvildate = models.CharField(db_column='TahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    ginvid = models.CharField(db_column='GInvId', max_length=36, blank=True, null=True)
    gcontractid = models.CharField(db_column='GContractId', max_length=36, blank=True, null=True)
    centerprojectid1 = models.CharField(db_column='CenterProjectId1', max_length=36, blank=True, null=True)
    centerprojectid2 = models.CharField(db_column='CenterProjectId2', max_length=36, blank=True, null=True)
    masrafunitid = models.CharField(db_column='MasrafUnitId', max_length=36, blank=True, null=True)
    estelamno = models.CharField(db_column='EstelamNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    estelamdate = models.CharField(db_column='EstelamDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gcurrencytypeid = models.CharField(db_column='GCurrencyTypeID', max_length=36, blank=True, null=True)
    currencyrate = models.DecimalField(db_column='CurrencyRate', max_digits=19, decimal_places=4)
    requestman = models.CharField(db_column='RequestMan', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    faniexpiredate = models.CharField(db_column='FaniExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maliexpiredate = models.CharField(db_column='MaliExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    mohlattahvildate = models.CharField(db_column='MohlatTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maintahvildate = models.CharField(db_column='MainTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    penaltypercent = models.DecimalField(db_column='PenaltyPercent', max_digits=18, decimal_places=8, blank=True, null=True)
    penaltyprice = models.DecimalField(db_column='PenaltyPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    forcevat = models.BooleanField(db_column='ForceVAT')
    cancelby = models.CharField(db_column='CancelBy', max_length=36, blank=True, null=True)
    canceldate = models.CharField(db_column='CancelDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'SaleRequestMaster'
        unique_together = (('salerequestno', 'accyear'),)


class Salerequestdetail(models.Model):
    # 3. Change to AutoField with primary_key=True
    salerequestdetailid = models.AutoField(db_column='SaleRequestDetailID', primary_key=True)
    salerequestmasterid = models.IntegerField(db_column='SaleRequestMasterID', blank=True, null=True)
    kalaid = models.IntegerField(db_column='KalaID', blank=True, null=True)
    quantity = models.DecimalField(db_column='Quantity', max_digits=20, decimal_places=8, blank=True, null=True)
    unitprice = models.DecimalField(db_column='UnitPrice', max_digits=18, decimal_places=0)
    kalaunitid = models.IntegerField(db_column='KalaUnitID', blank=True, null=True)
    secunitquantity = models.DecimalField(db_column='SecUnitQuantity', max_digits=20, decimal_places=8, blank=True, null=True)
    secunitprice = models.DecimalField(db_column='SecUnitPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    kalasecunitid = models.IntegerField(db_column='KalaSecUnitID', blank=True, null=True)
    gsalerequestdetailid = models.CharField(db_column='GSaleRequestDetailID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    othercost = models.DecimalField(db_column='OtherCost', max_digits=18, decimal_places=0, blank=True, null=True)
    discount = models.DecimalField(db_column='Discount', max_digits=18, decimal_places=0, blank=True, null=True)
    gsalerequestmasterid = models.CharField(db_column='GSaleRequestMasterID', max_length=36, blank=True, null=True)
    gkalaid = models.CharField(db_column='GKalaID', max_length=36, blank=True, null=True)
    gkalasecunitid = models.CharField(db_column='GKalaSecUnitID', max_length=36, blank=True, null=True)
    descript = models.CharField(db_column='Descript', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    sefareshno = models.CharField(db_column='SefareshNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    radyabino = models.CharField(db_column='RadyabiNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    gawardkalaid = models.CharField(db_column='GAwardKalaID', max_length=36, blank=True, null=True)
    awardamount = models.DecimalField(db_column='AwardAmount', max_digits=20, decimal_places=8, blank=True, null=True)
    salerequestdetailstatuscode = models.SmallIntegerField(db_column='SaleRequestDetailStatusCode')
    canchangeaward = models.BooleanField(db_column='CanChangeAward')
    uniqueid = models.CharField(db_column='UniqueId', max_length=36)
    prefactoruniqueid = models.CharField(db_column='PreFactorUniqueId', max_length=36, blank=True, null=True)
    estelamno = models.CharField(db_column='EstelamNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    estelamdate = models.CharField(db_column='EstelamDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    estelamanswerdate = models.CharField(db_column='EstelamAnswerDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gcurrencytypeid = models.CharField(db_column='GCurrencyTypeID', max_length=36, blank=True, null=True)
    currencyrate = models.DecimalField(db_column='CurrencyRate', max_digits=19, decimal_places=4)
    currencyprice = models.DecimalField(db_column='CurrencyPrice', max_digits=19, decimal_places=4)
    gattributedetailid = models.CharField(db_column='GAttributeDetailID', max_length=36, blank=True, null=True)
    okby = models.CharField(db_column='OkBy', max_length=36, blank=True, null=True)
    okdate = models.CharField(db_column='OkDate', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    okdesc = models.CharField(db_column='OkDesc', max_length=250, db_collation='Arabic_CI_AS', blank=True, null=True)
    reasonoknokdesc = models.CharField(db_column='ReasonOkNokDesc', max_length=250, db_collation='Arabic_CI_AS', blank=True, null=True)
    faniexpiredate = models.CharField(db_column='FaniExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maliexpiredate = models.CharField(db_column='MaliExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    mohlattahvildate = models.CharField(db_column='MohlatTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maintahvildate = models.CharField(db_column='MainTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    penaltypercent = models.DecimalField(db_column='PenaltyPercent', max_digits=18, decimal_places=8, blank=True, null=True)
    penaltyprice = models.DecimalField(db_column='PenaltyPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    rowid = models.IntegerField(db_column='RowId')
    kalamojodi = models.DecimalField(db_column='KalaMojodi', max_digits=25, decimal_places=8)

    class Meta:
        managed = False
        db_table = 'SaleRequestDetail'
        unique_together = (('gsalerequestmasterid', 'gkalaid', 'descript'),)


class Salerequestdetailstatus(models.Model):
    salerequestdetailstatuscode = models.SmallIntegerField(db_column='SaleRequestDetailStatusCode', primary_key=True)
    salerequestdetailstatusname = models.CharField(db_column='SaleRequestDetailStatusName', max_length=50, db_collation='Arabic_CI_AS')

    class Meta:
        managed = False
        db_table = 'SaleRequestDetailStatus'


class Tblkala(models.Model):
    kalaid = models.IntegerField(db_column='KalaID')
    kalano = models.CharField(db_column='KalaNo', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    kalaname = models.CharField(db_column='KalaName', max_length=200, db_collation='Arabic_CI_AS')
    vahed1 = models.CharField(max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    mojodictrl = models.CharField(db_column='MojodiCtrl', max_length=1, db_collation='Arabic_CI_AS')
    fanino = models.CharField(db_column='FaniNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    peygirino = models.CharField(db_column='PeygiriNo', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)
    length = models.CharField(db_column='Length', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    high = models.CharField(db_column='High', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    width = models.CharField(db_column='Width', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    weight = models.CharField(db_column='Weight', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    kalastatus = models.CharField(db_column='KalaStatus', max_length=1, db_collation='Arabic_CI_AS', blank=True, null=True)
    kimage = models.BinaryField(db_column='kImage', blank=True, null=True)
    height = models.IntegerField(db_column='HEIGHT', blank=True, null=True)
    scale = models.IntegerField(db_column='SCALE')
    barcode = models.CharField(db_column='barCode', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    kaladesc = models.CharField(db_column='KalaDesc', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    kaladesc2 = models.CharField(db_column='KalaDesc2', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    kaladesc3 = models.CharField(db_column='KalaDesc3', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    kaladesc4 = models.CharField(db_column='KalaDesc4', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    irancode = models.CharField(db_column='IranCode', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    gkalaid = models.CharField(db_column='GKalaID', primary_key=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gparentid = models.CharField(db_column='GParentID', max_length=36, blank=True, null=True)
    gkalaunitid = models.CharField(db_column='GKalaUnitID', max_length=36, blank=True, null=True)
    ggroupid = models.CharField(db_column='GGroupID', max_length=36, blank=True, null=True)
    invkalatypeid = models.IntegerField(db_column='InvKalaTypeID')
    kalagroup = models.BooleanField(db_column='KalaGroup')
    havewarranty = models.BooleanField(db_column='HaveWarranty')
    havedaghi = models.BooleanField(db_column='HaveDaghi')
    warrantymonth = models.IntegerField(db_column='WarrantyMonth')
    serialforce = models.BooleanField(db_column='SerialForce')
    serialpazir = models.BooleanField(db_column='SerialPazir')
    saleinternet = models.BooleanField(db_column='SaleInternet')
    kalabatch = models.DecimalField(db_column='KalaBatch', max_digits=20, decimal_places=8, blank=True, null=True)
    saleintablet = models.BooleanField(db_column='SaleInTablet')
    tabletorder = models.IntegerField(db_column='TabletOrder')
    active = models.BooleanField(db_column='Active')
    zaribtablet = models.IntegerField(db_column='ZaribTablet', blank=True, null=True)
    effective = models.BooleanField(db_column='Effective')
    maliat = models.BooleanField(db_column='Maliat')
    gvarietyid = models.CharField(db_column='GVarietyId', max_length=36, blank=True, null=True)
    gbrandid = models.CharField(db_column='GBrandId', max_length=36, blank=True, null=True)
    gmodelkalaid = models.CharField(db_column='GModelKalaId', max_length=36, blank=True, null=True)
    gcountryid = models.CharField(db_column='GCountryId', max_length=36, blank=True, null=True)
    kalalabel = models.CharField(db_column='KalaLabel', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    selprice = models.DecimalField(db_column='SelPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    buyprice = models.DecimalField(db_column='BuyPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    amount = models.DecimalField(db_column='Amount', max_digits=18, decimal_places=0, blank=True, null=True)
    yektaidentity = models.CharField(db_column='YektaIdentity', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    yektavahed = models.CharField(db_column='YektaVahed', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    yektaname = models.CharField(db_column='YektaName', max_length=400, db_collation='Arabic_CI_AS', blank=True, null=True)
    yektadedicate = models.CharField(db_column='YektaDedicate', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    yektadedicatename = models.CharField(db_column='YektaDedicateName', max_length=400, db_collation='Arabic_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tblKala'


class Salerequeststatus(models.Model):
    salerequeststatuscode = models.SmallIntegerField(db_column='SaleRequestStatusCode', primary_key=True)
    salerequeststatusname = models.CharField(db_column='SaleRequestStatusName', max_length=50, db_collation='Arabic_CI_AS')
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'SaleRequestStatus'


class Statementprice(models.Model):
    statementpriceid = models.IntegerField(db_column='StatementPriceID')
    statementpricemainid = models.IntegerField(db_column='StatementPriceMainID', blank=True, null=True)
    kalaid = models.IntegerField(db_column='KalaID', blank=True, null=True)
    customergroupid = models.IntegerField(db_column='CustomerGroupID', blank=True, null=True)
    fromquantity = models.DecimalField(db_column='FromQuantity', max_digits=18, decimal_places=0)
    toquantity = models.DecimalField(db_column='ToQuantity', max_digits=18, decimal_places=0)
    price = models.DecimalField(db_column='Price', max_digits=18, decimal_places=0)
    pricetypecode = models.SmallIntegerField(db_column='PriceTypeCode')
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gstatementpriceid = models.CharField(db_column='GStatementPriceID', max_length=36)
    gstatementpricemainid = models.CharField(db_column='GStatementPriceMainID', max_length=36, blank=True, null=True)
    gcustomergroupid = models.CharField(db_column='GCustomerGroupID', max_length=36, blank=True, null=True)
    gkalaid = models.CharField(db_column='GKalaID', max_length=36, blank=True, null=True)
    pricearz = models.DecimalField(db_column='PriceArz', max_digits=18, decimal_places=4, blank=True, null=True)
    spno = models.CharField(db_column='SpNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    gkalasecunitid = models.CharField(db_column='GKalaSecUnitID', max_length=36, blank=True, null=True)
    secunitprice = models.DecimalField(db_column='SecUnitPrice', max_digits=18, decimal_places=0, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'StatementPrice'


class TuaUser(models.Model):
    uid = models.CharField(db_column='uID', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    upw = models.CharField(db_column='uPW', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    uname = models.CharField(db_column='uName', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    utitle = models.CharField(db_column='uTitle', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    uactive = models.BooleanField(db_column='uActive')
    udate = models.CharField(db_column='uDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    ucode = models.IntegerField(db_column='uCode')
    isadmin = models.BooleanField(db_column='isAdmin', blank=True, null=True)
    persheet = models.CharField(db_column='PerSheet', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    hasmessage = models.BooleanField(db_column='HasMessage', blank=True, null=True)
    messagekind = models.CharField(db_column='MessageKind', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    alarmtypecode = models.CharField(db_column='AlarmTypeCode', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    gucode = models.CharField(db_column='GuCode', primary_key=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    emailaddress = models.CharField(db_column='EmailAddress', max_length=150, db_collation='Arabic_CI_AS', blank=True, null=True)
    emailpass = models.CharField(db_column='EmailPass', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    hasletter = models.BooleanField(db_column='HasLetter', blank=True, null=True)
    havenewversion = models.BooleanField(db_column='HaveNewVersion')
    dailyalarm = models.BooleanField(db_column='DailyAlarm')
    lastalarmseendate = models.CharField(db_column='LastAlarmSeenDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    csmobile = models.CharField(db_column='CSMobile', max_length=11, db_collation='Arabic_CI_AS', blank=True, null=True)
    cspassword = models.CharField(db_column='CSPassword', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    uaddress = models.CharField(db_column='uAddress', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)
    ubirthdate = models.CharField(db_column='uBirthDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    pwdtypecode = models.IntegerField(db_column='PwdTypeCode')
    canbackedup = models.BooleanField(db_column='CanBackedUp', blank=True, null=True)
    wpu = models.CharField(db_column='WPU', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    pluspass = models.CharField(max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'TUA_User'


class Branches(models.Model):
    branchid = models.IntegerField(db_column='BranchId')
    branchcode = models.CharField(db_column='BranchCode', max_length=5, db_collation='Arabic_CI_AS')
    branchname = models.CharField(db_column='BranchName', max_length=50, db_collation='Arabic_CI_AS')
    subdetailid = models.IntegerField(db_column='SubDetailID', blank=True, null=True)
    gbranchid = models.CharField(db_column='GBranchId', primary_key=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gsubdetailid = models.CharField(db_column='GSubDetailID', max_length=36, blank=True, null=True)
    closefactordate = models.CharField(db_column='CloseFactorDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    closeoperationdate = models.CharField(db_column='CloseOperationDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gbranchgroupid = models.CharField(db_column='GBranchGroupID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'Branches'


class Salerequesttovisitor(models.Model):
    salerequesttovisitorid = models.AutoField(db_column='SaleRequestToVisitorId', primary_key=True)
    visitorid = models.IntegerField(db_column='VisitorID', blank=True, null=True)
    salerequestid = models.IntegerField(db_column='SaleRequestId', blank=True, null=True)
    porsant = models.DecimalField(db_column='Porsant', max_digits=18, decimal_places=2)
    istafzil5 = models.BooleanField(db_column='IsTafzil5', blank=True, null=True)
    gsalerequesttovisitorid = models.CharField(db_column='GSaleRequestToVisitorId', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gvisitorid = models.CharField(db_column='GVisitorID', max_length=36, blank=True, null=True)
    gsalerequestid = models.CharField(db_column='GSaleRequestId', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'SaleRequestToVisitor'


class Prefactormaster(models.Model):
    prefactormasterid = models.AutoField(db_column='PreFactorMasterID', primary_key=True)
    prefactorno = models.CharField(db_column='PreFactorNo', max_length=50, db_collation='Arabic_CI_AS')
    prefactordate = models.CharField(db_column='PreFactorDate', max_length=10, db_collation='Arabic_CI_AS')
    receipttypecode = models.SmallIntegerField(db_column='ReceiptTypeCode', blank=True, null=True)
    prefactorstatuscode = models.SmallIntegerField(db_column='PreFactorStatusCode', blank=True, null=True)
    typesalecode = models.SmallIntegerField(db_column='TypeSaleCode', blank=True, null=True)
    transferlocationcode = models.SmallIntegerField(db_column='TransferLocationCode', blank=True, null=True)
    pishdaryaftprice = models.DecimalField(db_column='PishDaryaftPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    totalsumefect = models.SmallIntegerField(db_column='TotalSumEfect', blank=True, null=True)
    pishdaryaftpercent = models.DecimalField(db_column='PishDaryaftPercent', max_digits=18, decimal_places=2, blank=True, null=True)
    creditduration = models.IntegerField(db_column='CreditDuration', blank=True, null=True)
    accyear = models.IntegerField(db_column='AccYear', blank=True, null=True)
    createddate = models.CharField(db_column='CreatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    lastupdateddate = models.CharField(db_column='LastUpdatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    okdate = models.CharField(db_column='OkDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    requestman = models.CharField(db_column='RequestMan', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    descriptions = models.CharField(db_column='Descriptions', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    gprefactormasterid = models.CharField(db_column='GPreFactorMasterID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    atfno = models.CharField(db_column='AtfNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    ispersonal = models.BooleanField(db_column='IsPersonal', blank=True, null=True)
    gbranchid = models.CharField(db_column='GBranchID', max_length=36, blank=True, null=True)
    gcustomerid = models.CharField(db_column='GCustomerID', max_length=36, blank=True, null=True)
    gsalerequestmasterid = models.CharField(db_column='GSaleRequestMasterID', max_length=36, blank=True, null=True)
    gcreatedby = models.CharField(db_column='GCreatedBy', max_length=36, blank=True, null=True)
    glastupdatedby = models.CharField(db_column='GLastUpdatedBy', max_length=36, blank=True, null=True)
    gokby = models.CharField(db_column='GOkBy', max_length=36, blank=True, null=True)
    gsubdetailid4 = models.CharField(db_column='GSubDetailID4', max_length=36, blank=True, null=True)
    gsubdetailid5 = models.CharField(db_column='GSubDetailID5', max_length=36, blank=True, null=True)
    prefactordescript3 = models.CharField(db_column='PreFactorDescript3', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    prefactordescript1 = models.CharField(db_column='PreFactorDescript1', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    prefactordescript2 = models.CharField(db_column='PreFactorDescript2', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    prefactordescript4 = models.CharField(db_column='PreFactorDescript4', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    prefactordescript5 = models.CharField(db_column='PreFactorDescript5', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    createdtime = models.CharField(db_column='CreatedTime', max_length=8, db_collation='Arabic_CI_AS', blank=True, null=True)
    gdistributorid = models.CharField(db_column='GDistributorID', max_length=36, blank=True, null=True)
    ginvid = models.CharField(db_column='GInvID', max_length=36, blank=True, null=True)
    gorderstockid = models.CharField(db_column='GOrderStockID', max_length=36, blank=True, null=True)
    lastupdatedtime = models.CharField(db_column='LastUpdatedTime', max_length=8, db_collation='Arabic_CI_AS', blank=True, null=True)
    oktime = models.CharField(db_column='OkTime', max_length=8, db_collation='Arabic_CI_AS', blank=True, null=True)
    facturetype = models.IntegerField(db_column='FactureType')
    gsalerequestid = models.CharField(db_column='GSaleRequestID', max_length=36, blank=True, null=True)
    centerprojectid1 = models.CharField(db_column='CenterProjectId1', max_length=36, blank=True, null=True)
    centerprojectid2 = models.CharField(db_column='CenterProjectId2', max_length=36, blank=True, null=True)
    masrafunitid = models.CharField(db_column='MasrafUnitId', max_length=36, blank=True, null=True)
    debittafzilid5 = models.CharField(db_column='DebitTafzilID5', max_length=36, blank=True, null=True)
    debittafzilid6 = models.CharField(db_column='DebitTafzilID6', max_length=36, blank=True, null=True)
    gcurrencytypeid = models.CharField(db_column='GCurrencyTypeID', max_length=36, blank=True, null=True)
    currencyrate = models.DecimalField(db_column='CurrencyRate', max_digits=19, decimal_places=4, blank=True, null=True)
    mabna = models.IntegerField(db_column='Mabna', blank=True, null=True)
    estelamno = models.CharField(db_column='EstelamNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    estelamdate = models.CharField(db_column='EstelamDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    faniexpiredate = models.CharField(db_column='FaniExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maliexpiredate = models.CharField(db_column='MaliExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    mohlattahvildate = models.CharField(db_column='MohlatTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maintahvildate = models.CharField(db_column='MainTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    penaltypercent = models.DecimalField(db_column='PenaltyPercent', max_digits=18, decimal_places=8, blank=True, null=True)
    penaltyprice = models.DecimalField(db_column='PenaltyPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    forcevat = models.BooleanField(db_column='ForceVAT')
    isbuy = models.BooleanField(db_column='IsBuy')
    copyfromprefactorid = models.CharField(db_column='CopyFromPreFactorId', max_length=36, blank=True, null=True)
    greceipttypeid = models.CharField(db_column='GReceiptTypeID', max_length=36, blank=True, null=True)
    gebtalreasonid = models.CharField(db_column='GEbtalReasonID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'PreFactorMaster'
        unique_together = (('prefactorno', 'accyear', 'isbuy'),)


class Prefactordetail(models.Model):
    prefactordetailid = models.AutoField(db_column='PreFactorDetailID', primary_key=True)
    quantity = models.DecimalField(db_column='Quantity', max_digits=20, decimal_places=8, blank=True, null=True)
    unitprice = models.DecimalField(db_column='UnitPrice', max_digits=18, decimal_places=0)
    secunitquantity = models.DecimalField(db_column='SecUnitQuantity', max_digits=20, decimal_places=8, blank=True, null=True)
    secunitprice = models.DecimalField(db_column='SecUnitPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    othercost = models.DecimalField(db_column='OtherCost', max_digits=18, decimal_places=0, blank=True, null=True)
    discount = models.DecimalField(db_column='Discount', max_digits=18, decimal_places=0, blank=True, null=True)
    gprefactordetailid = models.CharField(db_column='GPreFactorDetailID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gprefactormasterid = models.CharField(db_column='GPreFactorMasterID', max_length=36, blank=True, null=True)
    gkalaid = models.CharField(db_column='GKalaID', max_length=36, blank=True, null=True)
    gkalasecunitid = models.CharField(db_column='GKalaSecUnitID', max_length=36, blank=True, null=True)
    descript = models.CharField(db_column='Descript', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    sefareshno = models.CharField(db_column='SefareshNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    radyabino = models.CharField(db_column='RadyabiNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    gawardkalaid = models.CharField(db_column='GAwardKalaID', max_length=36, blank=True, null=True)
    awardamount = models.DecimalField(db_column='AwardAmount', max_digits=20, decimal_places=8, blank=True, null=True)
    canchangeunitprice = models.BooleanField(db_column='CanChangeUnitPrice')
    ginvid = models.CharField(db_column='GInvId', max_length=36, blank=True, null=True)
    pishdaryaftprice = models.DecimalField(db_column='PishDaryaftPrice', max_digits=18, decimal_places=0)
    gsalerequestid = models.CharField(db_column='GSaleRequestID', max_length=36, blank=True, null=True)
    centerprojectid1 = models.CharField(db_column='CenterProjectId1', max_length=36, blank=True, null=True)
    centerprojectid2 = models.CharField(db_column='CenterProjectId2', max_length=36, blank=True, null=True)
    masrafunitid = models.CharField(db_column='MasrafUnitId', max_length=36, blank=True, null=True)
    managerdesc = models.CharField(db_column='ManagerDesc', max_length=300, db_collation='Arabic_CI_AS', blank=True, null=True)
    canchangeaward = models.BooleanField(db_column='CanChangeAward')
    prefactordetailstatuscode = models.IntegerField(db_column='PreFactorDetailStatusCode')
    okby = models.CharField(db_column='OkBy', max_length=36, blank=True, null=True)
    okdate = models.CharField(db_column='OkDate', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    okdesc = models.CharField(db_column='OkDesc', max_length=250, db_collation='Arabic_CI_AS', blank=True, null=True)
    uniqueid = models.CharField(db_column='UniqueId', max_length=36)
    estelamno = models.CharField(db_column='EstelamNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    estelamdate = models.CharField(db_column='EstelamDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    estelamanswerdate = models.CharField(db_column='EstelamAnswerDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gcurrencytypeid = models.CharField(db_column='GCurrencyTypeID', max_length=36, blank=True, null=True)
    currencyrate = models.DecimalField(db_column='CurrencyRate', max_digits=19, decimal_places=4)
    currencyprice = models.DecimalField(db_column='CurrencyPrice', max_digits=19, decimal_places=4)
    gattributedetailid = models.CharField(db_column='GAttributeDetailID', max_length=36, blank=True, null=True)
    reasonoknokdesc = models.CharField(db_column='ReasonOkNokDesc', max_length=250, db_collation='Arabic_CI_AS', blank=True, null=True)
    faniexpiredate = models.CharField(db_column='FaniExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maliexpiredate = models.CharField(db_column='MaliExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    mohlattahvildate = models.CharField(db_column='MohlatTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maintahvildate = models.CharField(db_column='MainTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    penaltypercent = models.DecimalField(db_column='PenaltyPercent', max_digits=18, decimal_places=8, blank=True, null=True)
    penaltyprice = models.DecimalField(db_column='PenaltyPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    rowid = models.IntegerField(db_column='RowId')

    class Meta:
        managed = False
        db_table = 'PreFactorDetail'
        unique_together = (('gprefactormasterid', 'gkalaid', 'descript'),)


class Prefactordetailstatus(models.Model):
    prefactordetailstatuscode = models.IntegerField(db_column='PreFactorDetailStatusCode', primary_key=True)
    prefactordetailstatusname = models.CharField(db_column='PreFactorDetailStatusName', max_length=50, db_collation='Arabic_CI_AS')

    class Meta:
        managed = False
        db_table = 'PreFactorDetailStatus'


class Prefactortovisitor(models.Model):
    prefactortovisitorid = models.AutoField(db_column='PreFactorToVisitorId', primary_key=True)
    visitorid = models.IntegerField(db_column='VisitorID', blank=True, null=True)
    prefactorid = models.IntegerField(db_column='PreFactorId', blank=True, null=True)
    porsant = models.DecimalField(db_column='Porsant', max_digits=18, decimal_places=2)
    istafzil5 = models.BooleanField(db_column='IsTafzil5', blank=True, null=True)
    gvisitorid = models.CharField(db_column='GVisitorID', max_length=36, blank=True, null=True)
    gprefactorid = models.CharField(db_column='GPreFactorId', max_length=36, blank=True, null=True)
    gprefactortovisitorid = models.CharField(db_column='GPreFactorToVisitorId', max_length=36, blank=True, null=True)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'PreFactorToVisitor'


class Salefactormaster(models.Model):
    salefactormasterid = models.AutoField(db_column='SaleFactorMasterID', primary_key=True)
    salefactorno = models.CharField(db_column='SaleFactorNo', max_length=50, db_collation='Arabic_CI_AS')
    salefactordate = models.CharField(db_column='SaleFactorDate', max_length=10, db_collation='Arabic_CI_AS')
    receipttypecode = models.SmallIntegerField(db_column='ReceiptTypeCode', blank=True, null=True)
    salefactorstatuscode = models.SmallIntegerField(db_column='SaleFactorStatusCode', blank=True, null=True)
    typesalecode = models.SmallIntegerField(db_column='TypeSaleCode', blank=True, null=True)
    transferlocationcode = models.SmallIntegerField(db_column='TransferLocationCode', blank=True, null=True)
    mabnakind = models.SmallIntegerField(db_column='MabnaKind', blank=True, null=True)
    accyear = models.IntegerField(db_column='AccYear', blank=True, null=True)
    salefactordesc = models.CharField(db_column='SaleFactorDesc', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    creditduration = models.IntegerField(db_column='CreditDuration', blank=True, null=True)
    kosor = models.DecimalField(db_column='Kosor', max_digits=18, decimal_places=0, blank=True, null=True)
    daryaftkindcode = models.SmallIntegerField(db_column='DaryaftKindCode', blank=True, null=True)
    atfno = models.CharField(db_column='AtfNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    ispersonal = models.BooleanField(db_column='IsPersonal', blank=True, null=True)
    gsalefactormasterid = models.CharField(db_column='GSaleFactorMasterID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    discount = models.DecimalField(db_column='Discount', max_digits=18, decimal_places=0, blank=True, null=True)
    percentdiscount = models.DecimalField(db_column='PercentDiscount', max_digits=18, decimal_places=0, blank=True, null=True)
    gbranchid = models.CharField(db_column='GBranchID', max_length=36, blank=True, null=True)
    gcustomerid = models.CharField(db_column='GCustomerID', max_length=36, blank=True, null=True)
    ginvid = models.CharField(db_column='GInvID', max_length=36, blank=True, null=True)
    gcreatedby = models.CharField(db_column='GCreatedBy', max_length=36, blank=True, null=True)
    glastupdatedby = models.CharField(db_column='GLastUpdatedBy', max_length=36, blank=True, null=True)
    gokby = models.CharField(db_column='GOkBy', max_length=36, blank=True, null=True)
    gsubdetailid4 = models.CharField(db_column='GSubDetailID4', max_length=36, blank=True, null=True)
    gsubdetailid5 = models.CharField(db_column='GSubDetailID5', max_length=36, blank=True, null=True)
    gmabnaoperid = models.CharField(db_column='GMabnaOperID', max_length=36, blank=True, null=True)
    gorderstockid = models.CharField(db_column='GOrderStockID', max_length=36, blank=True, null=True)
    gdaryaftid = models.CharField(db_column='GDaryaftID', max_length=36, blank=True, null=True)
    gsanadid = models.CharField(db_column='GSanadID', max_length=36, blank=True, null=True)
    gmdaryaftaccid = models.CharField(db_column='GMDaryaftAccID', max_length=36, blank=True, null=True)
    gmporsantaccid = models.CharField(db_column='GMPorsantAccID', max_length=36, blank=True, null=True)
    createddate = models.CharField(db_column='CreatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    lastupdateddate = models.CharField(db_column='LastUpdatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    okdate = models.CharField(db_column='OkDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gebtalsanadid = models.CharField(db_column='GEbtalSanadID', max_length=36, blank=True, null=True)
    salefactordescript1 = models.CharField(db_column='SaleFactorDescript1', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    gvisitorid = models.CharField(db_column='GVisitorID', max_length=36, blank=True, null=True)
    salefactordescript2 = models.CharField(db_column='SaleFactorDescript2', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    salefactordescript3 = models.CharField(db_column='SaleFactorDescript3', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    salefactordescript4 = models.CharField(db_column='SaleFactorDescript4', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    salefactordescript5 = models.CharField(db_column='SaleFactorDescript5', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    showcustomerdebit = models.BooleanField(db_column='ShowCustomerDebit', blank=True, null=True)
    greceipttypeid = models.CharField(db_column='GReceiptTypeID', max_length=36, blank=True, null=True)
    islegal = models.BooleanField(db_column='IsLegal')
    legalno = models.CharField(db_column='LegalNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    sendwayscode = models.SmallIntegerField(db_column='SendWaysCode')
    gtahvilgirandeid = models.CharField(db_column='GTahvilGirandeID', max_length=36, blank=True, null=True)
    gcurrencytypeid = models.CharField(db_column='GCurrencyTypeID', max_length=36, blank=True, null=True)
    currencyrate = models.DecimalField(db_column='CurrencyRate', max_digits=19, decimal_places=4, blank=True, null=True)
    needtoedit = models.BooleanField(db_column='NeedToEdit')
    sentstatuscode = models.IntegerField(db_column='SentStatusCode', blank=True, null=True)
    mashmolkindcode = models.IntegerField(db_column='MashmolKindCode', blank=True, null=True)
    salefactortime = models.CharField(db_column='SaleFactorTime', max_length=5, db_collation='Arabic_CI_AS')
    gdistributorid = models.CharField(db_column='GDistributorID', max_length=36, blank=True, null=True)
    debittafzilid4 = models.CharField(db_column='DebitTafzilID4', max_length=36, blank=True, null=True)
    credittafzilid4 = models.CharField(db_column='CreditTafzilID4', max_length=36, blank=True, null=True)
    debittafzilid5 = models.CharField(db_column='DebitTafzilID5', max_length=36, blank=True, null=True)
    debittafzilid6 = models.CharField(db_column='DebitTafzilID6', max_length=36, blank=True, null=True)
    credittafzilid5 = models.CharField(db_column='CreditTafzilID5', max_length=36, blank=True, null=True)
    credittafzilid6 = models.CharField(db_column='CreditTafzilID6', max_length=36, blank=True, null=True)
    destinationcountry = models.CharField(db_column='DestinationCountry', max_length=150, db_collation='Arabic_CI_AS', blank=True, null=True)
    moamelecountry = models.CharField(db_column='MoameleCountry', max_length=150, db_collation='Arabic_CI_AS', blank=True, null=True)
    namayandeezhar = models.CharField(db_column='NamayandeEzhar', max_length=150, db_collation='Arabic_CI_AS', blank=True, null=True)
    ersalbarcount = models.CharField(db_column='ErsalBarCount', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    hamltype = models.CharField(db_column='HamlType', max_length=150, db_collation='Arabic_CI_AS', blank=True, null=True)
    gomrokin = models.CharField(db_column='GomrokIn', max_length=150, db_collation='Arabic_CI_AS', blank=True, null=True)
    gomrokout = models.CharField(db_column='GomrokOut', max_length=150, db_collation='Arabic_CI_AS', blank=True, null=True)
    tahvilsharayet = models.CharField(db_column='TahvilSharayet', max_length=150, db_collation='Arabic_CI_AS', blank=True, null=True)
    arztype = models.CharField(db_column='ArzType', max_length=150, db_collation='Arabic_CI_AS', blank=True, null=True)
    miladidate = models.DateTimeField(db_column='MiladiDate')
    ezharnameserial = models.CharField(db_column='EzharnameSerial', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    pishdaryaftprice = models.DecimalField(db_column='PishDaryaftPrice', max_digits=18, decimal_places=0)
    gpishdaryaftaccid = models.CharField(db_column='GPishDaryaftAccId', max_length=36, blank=True, null=True)
    gpishdaryafttafzilid = models.CharField(db_column='GPishDaryaftTafzilId', max_length=36, blank=True, null=True)
    gpishdaryafttafzilid5 = models.CharField(db_column='GPishDaryaftTafzilId5', max_length=36, blank=True, null=True)
    gpishdaryafttafzilid6 = models.CharField(db_column='GPishDaryaftTafzilId6', max_length=36, blank=True, null=True)
    customerdebit = models.DecimalField(db_column='CustomerDebit', max_digits=18, decimal_places=0)
    forcevat = models.BooleanField(db_column='ForceVAT')
    requestman = models.CharField(db_column='RequestMan', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    isbroker = models.BooleanField(db_column='IsBroker')
    gcontactsid = models.CharField(db_column='GContactsID', max_length=36, blank=True, null=True)
    merchantid = models.IntegerField(db_column='MerchantId')
    operatorid = models.IntegerField(db_column='OperatorId', blank=True, null=True)
    senttocustclubdate = models.DateTimeField(db_column='SentToCustClubDate', blank=True, null=True)
    estelamno = models.CharField(db_column='EstelamNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    estelamdate = models.CharField(db_column='EstelamDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    faniexpiredate = models.CharField(db_column='FaniExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maliexpiredate = models.CharField(db_column='MaliExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    mohlattahvildate = models.CharField(db_column='MohlatTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maintahvildate = models.CharField(db_column='MainTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    penaltypercent = models.DecimalField(db_column='PenaltyPercent', max_digits=18, decimal_places=8, blank=True, null=True)
    penaltyprice = models.DecimalField(db_column='PenaltyPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    savesanad = models.BooleanField(db_column='SaveSanad')
    gmsaleacccodeid = models.CharField(db_column='GMSaleAccCodeID', max_length=36, blank=True, null=True)
    datafromsavetr = models.CharField(db_column='DataFromSaveTR', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    deletedby = models.CharField(db_column='DeletedBy', max_length=36, blank=True, null=True)
    deleteddate = models.CharField(db_column='DeletedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    isusedcredit = models.BooleanField(db_column='IsUsedCredit')
    discountoffer = models.DecimalField(db_column='DiscountOffer', max_digits=18, decimal_places=0)
    usingcredit = models.DecimalField(db_column='UsingCredit', max_digits=18, decimal_places=0)
    newcredit = models.DecimalField(db_column='NewCredit', max_digits=18, decimal_places=0)
    descriptiondiscount = models.CharField(db_column='DescriptionDiscount', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)
    offercredit = models.DecimalField(db_column='OfferCredit', max_digits=18, decimal_places=0)
    descriptionoffer = models.CharField(db_column='DescriptionOffer', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)
    savetrid = models.CharField(db_column='SaveTrId', max_length=36, blank=True, null=True)
    prefactorcreditduration = models.IntegerField(db_column='PreFactorCreditDuration')
    sendtomoadian = models.BooleanField(db_column='SendToMoadian')
    moadianrefrenceid = models.CharField(db_column='MoadianRefrenceId', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    moadianuid = models.CharField(db_column='MoadianUID', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    sendtomoadiandatetime = models.DateTimeField(db_column='SendToMoadianDateTime', blank=True, null=True)
    needtomoadian = models.BooleanField(db_column='NeedToMoadian')
    ebtalrefrenceid = models.CharField(db_column='EbtalRefrenceId', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    ebtalmoadianuid = models.CharField(db_column='EbtalMoadianUID', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    ebtalmoadiandatetime = models.DateTimeField(db_column='EbtalMoadianDateTime', blank=True, null=True)
    taxid = models.CharField(db_column='TaxId', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    invoicetemplatecode = models.IntegerField(db_column='InvoiceTemplateCode', blank=True, null=True)
    tasviemethodcode = models.IntegerField(db_column='TasvieMethodCode', blank=True, null=True)
    cashprice = models.DecimalField(db_column='CashPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    creditprice = models.DecimalField(db_column='CreditPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    custpersontypecode = models.IntegerField(db_column='CustPersonTypeCode', blank=True, null=True)
    ebtaldate = models.CharField(db_column='EbtalDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    ebtaltime = models.CharField(db_column='EbtalTime', max_length=5, db_collation='Arabic_CI_AS', blank=True, null=True)
    ebtallegalno = models.CharField(db_column='EbtalLegalNo', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    editdate = models.CharField(db_column='EditDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    edittime = models.CharField(db_column='EditTime', max_length=5, db_collation='Arabic_CI_AS', blank=True, null=True)
    editlegalno = models.CharField(db_column='EditLegalNo', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    contractyekta = models.CharField(db_column='ContractYekta', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    gozarname = models.CharField(db_column='GozarName', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    gomrokcode = models.CharField(db_column='GomrokCode', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    parvanegomrok = models.CharField(db_column='ParvaneGomrok', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    isoffline = models.BooleanField(db_column='IsOffline')
    selerbranchcode = models.CharField(db_column='SelerBranchCode', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    buyerbranchcode = models.CharField(db_column='BuyerBranchCode', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    ebtalsanaddate = models.CharField(db_column='EbtalSanadDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    nosendtoclub = models.BooleanField(db_column='NoSendToClub')
    checkallinv = models.BooleanField(db_column='CheckAllInv', blank=True, null=True)
    isnine = models.BooleanField(db_column='IsNine', blank=True, null=True)
    descnine1 = models.CharField(db_column='DescNine1', max_length=30, db_collation='Arabic_CI_AS', blank=True, null=True)
    descnine2 = models.CharField(db_column='DescNine2', max_length=30, db_collation='Arabic_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'SaleFactorMaster'
        unique_together = (('salefactorno', 'accyear'),)


class Salefactordetail(models.Model):
    salefactordetailid = models.AutoField(db_column='SaleFactorDetailID', primary_key=True)
    quantity = models.DecimalField(db_column='Quantity', max_digits=20, decimal_places=8, blank=True, null=True)
    unitprice = models.DecimalField(db_column='UnitPrice', max_digits=20, decimal_places=6)
    secunitquantity = models.DecimalField(db_column='SecUnitQuantity', max_digits=20, decimal_places=8, blank=True, null=True)
    secunitprice = models.DecimalField(db_column='SecUnitPrice', max_digits=20, decimal_places=6)
    othercost = models.DecimalField(db_column='OtherCost', max_digits=20, decimal_places=6)
    discount = models.DecimalField(db_column='Discount', max_digits=20, decimal_places=6)
    daryaftkindcode = models.SmallIntegerField(db_column='DaryaftKindCode', blank=True, null=True)
    othercost_koli = models.DecimalField(db_column='OtherCost_Koli', max_digits=20, decimal_places=6)
    discount_koli = models.DecimalField(db_column='Discount_Koli', max_digits=20, decimal_places=6)
    gsalefactordetailid = models.CharField(db_column='GSaleFactorDetailID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    sefareshno = models.CharField(db_column='SefareshNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    radyabino = models.CharField(db_column='RadyabiNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    gsalefactormasterid = models.CharField(db_column='GSaleFactorMasterID', max_length=36, blank=True, null=True)
    gkalaid = models.CharField(db_column='GKalaID', max_length=36, blank=True, null=True)
    gkalasecunitid = models.CharField(db_column='GKalaSecUnitID', max_length=36, blank=True, null=True)
    kalano = models.CharField(db_column='KalaNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    autoassembly = models.BooleanField(db_column='AutoAssembly', blank=True, null=True)
    descript = models.CharField(db_column='Descript', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    saletype = models.SmallIntegerField(db_column='SaleType')
    gawardkalaid = models.CharField(db_column='GAwardKalaID', max_length=36, blank=True, null=True)
    awardamount = models.DecimalField(db_column='AwardAmount', max_digits=20, decimal_places=8, blank=True, null=True)
    canchangeunitprice = models.BooleanField(db_column='CanChangeUnitPrice')
    currencyprice = models.DecimalField(db_column='CurrencyPrice', max_digits=19, decimal_places=4)
    offpercent = models.DecimalField(db_column='OFFPercent', max_digits=18, decimal_places=2)
    orginalunitprice = models.DecimalField(db_column='OrginalUnitPrice', max_digits=20, decimal_places=6)
    ginvid = models.CharField(db_column='GInvId', max_length=36, blank=True, null=True)
    gorderstockid = models.CharField(db_column='GOrderStockID', max_length=36, blank=True, null=True)
    sumcurrencyprice = models.DecimalField(db_column='SumCurrencyPrice', max_digits=19, decimal_places=4)
    brokerid = models.CharField(db_column='BrokerId', max_length=36, blank=True, null=True)
    pishdaryaftprice = models.DecimalField(db_column='PishDaryaftPrice', max_digits=18, decimal_places=0)
    canchangeaward = models.BooleanField(db_column='CanChangeAward')
    fromserial = models.CharField(db_column='FromSerial', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    toserial = models.CharField(db_column='ToSerial', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    salecontractid = models.CharField(db_column='SaleContractId', max_length=36, blank=True, null=True)
    salecontractpercent = models.DecimalField(db_column='SaleContractPercent', max_digits=6, decimal_places=2)
    salecontractprice = models.DecimalField(db_column='SaleContractPrice', max_digits=18, decimal_places=0)
    uniqueid = models.CharField(db_column='UniqueId', max_length=36)
    goperatorid = models.CharField(db_column='GOperatorId', max_length=36, blank=True, null=True)
    estelamno = models.CharField(db_column='EstelamNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    estelamdate = models.CharField(db_column='EstelamDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    estelamanswerdate = models.CharField(db_column='EstelamAnswerDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gcurrencytypeid = models.CharField(db_column='GCurrencyTypeID', max_length=36, blank=True, null=True)
    currencyrate = models.DecimalField(db_column='CurrencyRate', max_digits=19, decimal_places=4)
    gattributedetailid = models.CharField(db_column='GAttributeDetailID', max_length=36, blank=True, null=True)
    salefactordetailstatuscode = models.IntegerField(db_column='SaleFactorDetailStatusCode')
    okby = models.CharField(db_column='OkBy', max_length=36, blank=True, null=True)
    okdate = models.CharField(db_column='OkDate', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    okdesc = models.CharField(db_column='OkDesc', max_length=250, db_collation='Arabic_CI_AS', blank=True, null=True)
    reasonoknokdesc = models.CharField(db_column='ReasonOkNokDesc', max_length=250, db_collation='Arabic_CI_AS', blank=True, null=True)
    faniexpiredate = models.CharField(db_column='FaniExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maliexpiredate = models.CharField(db_column='MaliExpireDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    mohlattahvildate = models.CharField(db_column='MohlatTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    maintahvildate = models.CharField(db_column='MainTahvilDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    penaltypercent = models.DecimalField(db_column='PenaltyPercent', max_digits=18, decimal_places=8, blank=True, null=True)
    penaltyprice = models.DecimalField(db_column='PenaltyPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    rowid = models.IntegerField(db_column='RowId')
    othercost_koli2 = models.DecimalField(db_column='OtherCost_Koli2', max_digits=20, decimal_places=6)
    discount_koli2 = models.DecimalField(db_column='Discount_Koli2', max_digits=20, decimal_places=6)
    othercostprice = models.DecimalField(db_column='OtherCostPrice', max_digits=18, decimal_places=0)
    canchangediscount = models.BooleanField(db_column='CanChangeDiscount')
    ayarprice = models.DecimalField(db_column='AyarPrice', max_digits=20, decimal_places=6)
    rialprice = models.DecimalField(db_column='RialPrice', max_digits=20, decimal_places=6)
    sepordeh10 = models.DecimalField(db_column='Sepordeh10', max_digits=20, decimal_places=6)
    tadiljahani = models.DecimalField(db_column='TadilJahani', max_digits=20, decimal_places=6)
    fixed = models.DecimalField(db_column='Fixed', max_digits=20, decimal_places=6)
    rialfixed = models.DecimalField(db_column='RialFixed', max_digits=20, decimal_places=6)
    nerkharzrooz = models.DecimalField(db_column='NerkhArzRooz', max_digits=20, decimal_places=6)
    extfld1 = models.CharField(db_column='ExtFld1', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    extfld2 = models.CharField(db_column='ExtFld2', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    extfld3 = models.CharField(db_column='ExtFld3', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    lastbuyprice = models.DecimalField(db_column='LastBuyPrice', max_digits=18, decimal_places=6)
    orderstockuniqueid = models.CharField(db_column='OrderStockUniqueId', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'SaleFactorDetail'
        unique_together = (('gkalaid', 'ginvid', 'descript', 'sefareshno', 'radyabino', 'gsalefactormasterid'),)


class Salefactortovisitor(models.Model):
    salefactortovisitorid = models.AutoField(db_column='SaleFactorToVisitorId', primary_key=True)
    visitorid = models.IntegerField(db_column='VisitorID', blank=True, null=True)
    salefactorid = models.IntegerField(db_column='SaleFactorId', blank=True, null=True)
    porsant = models.DecimalField(db_column='Porsant', max_digits=18, decimal_places=2)
    istafzil5 = models.BooleanField(db_column='IsTafzil5', blank=True, null=True)
    salereturn = models.SmallIntegerField(db_column='SaleReturn', blank=True, null=True)
    gsalefactortovisitorid = models.CharField(db_column='GSaleFactorToVisitorId', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gvisitorid = models.CharField(db_column='GVisitorID', max_length=36, blank=True, null=True)
    gsalefactorid = models.CharField(db_column='GSaleFactorId', max_length=36, blank=True, null=True)
    porsantprice = models.DecimalField(db_column='PorsantPrice', max_digits=18, decimal_places=0)

    class Meta:
        managed = False
        db_table = 'SaleFactorToVisitor'


class Salefactorstatus(models.Model):
    salefactorstatuscode = models.SmallIntegerField(db_column='SaleFactorStatusCode', primary_key=True)
    salefactorstatusname = models.CharField(db_column='SaleFactorStatusName', max_length=50, db_collation='Arabic_CI_AS')

    class Meta:
        managed = False
        db_table = 'SaleFactorStatus'


class Salefactorghest(models.Model):
    salefactorghestid = models.AutoField(db_column='SaleFactorGhestID', primary_key=True)
    ghestno = models.IntegerField(db_column='GhestNo')
    ghestprice = models.DecimalField(db_column='GhestPrice', max_digits=18, decimal_places=0)
    payprice = models.DecimalField(db_column='PayPrice', max_digits=18, decimal_places=0)
    gsalefactorghestid = models.CharField(db_column='GSaleFactorGhestID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gsalefactormasterid = models.CharField(db_column='GSaleFactorMasterID', max_length=36, blank=True, null=True)
    gsalefactordetailid = models.CharField(db_column='GSaleFactorDetailID', max_length=36, blank=True, null=True)
    gdaryaftid = models.CharField(db_column='GDaryaftID', max_length=36, blank=True, null=True)
    usercreate = models.BooleanField(db_column='UserCreate')
    daryafttypecode = models.SmallIntegerField(db_column='DaryaftTypeCode')
    gaccid = models.CharField(db_column='GAccId', max_length=36, blank=True, null=True)
    gsubdetailid = models.CharField(db_column='GSubDetailId', max_length=36, blank=True, null=True)
    gsubdetailid5 = models.CharField(db_column='GSubDetailId5', max_length=36, blank=True, null=True)
    gsubdetailid6 = models.CharField(db_column='GSubDetailId6', max_length=36, blank=True, null=True)
    shghestdate = models.CharField(db_column='ShGhestDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    shpaydate = models.CharField(db_column='ShPayDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gprefactormasterid = models.CharField(db_column='GPreFactorMasterID', max_length=36, blank=True, null=True)
    gprefactordetailid = models.CharField(db_column='GPreFactorDetailID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'SaleFactorGhest'


class Tblinv(models.Model):
    invid = models.IntegerField(db_column='InvID')
    invcode = models.CharField(db_column='InvCode', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    invname = models.CharField(db_column='InvName', max_length=50, db_collation='Arabic_CI_AS')
    ginvid = models.CharField(db_column='GInvID', primary_key=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gaccid = models.CharField(db_column='GAccID', max_length=36, blank=True, null=True)
    gtafzilid = models.CharField(db_column='GTafzilID', max_length=36, blank=True, null=True)
    gtafzilid5 = models.CharField(db_column='GTafzilID5', max_length=36, blank=True, null=True)
    gtafzilid6 = models.CharField(db_column='GTafzilID6', max_length=36, blank=True, null=True)
    gkasraccid = models.CharField(db_column='GKasrAccID', max_length=36, blank=True, null=True)
    gkasrtafzilid = models.CharField(db_column='GKasrTafzilID', max_length=36, blank=True, null=True)
    gkasrtafzilid5 = models.CharField(db_column='GKasrTafzilID5', max_length=36, blank=True, null=True)
    gkasrtafzilid6 = models.CharField(db_column='GKasrTafzilID6', max_length=36, blank=True, null=True)
    ginvgroupid = models.CharField(db_column='GInvGroupID', max_length=36, blank=True, null=True)
    havepeymankar = models.BooleanField(db_column='HavePeymankar')
    gcustomerid = models.CharField(db_column='GCustomerID', max_length=36, blank=True, null=True)
    nocalc = models.BooleanField(db_column='NoCalc')
    closeinvdate = models.CharField(db_column='CloseInvDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tblInv'


class ViewAllvisitors(models.Model):
    persontovisitortype = models.IntegerField(db_column='PersonToVisitorType')
    gpersontovisitorsid = models.CharField(db_column='GPersonToVisitorsID', max_length=36, blank=True, null=True)
    persontovisitorsid = models.IntegerField(db_column='PersonToVisitorsID')
    visitortypename = models.CharField(db_column='VisitorTypeName', max_length=10)
    visitorid = models.IntegerField(db_column='VisitorID')
    vizitorcode = models.CharField(db_column='VizitorCode', max_length=20, blank=True, null=True)
    vizitorname = models.CharField(db_column='VizitorName', max_length=101, blank=True, null=True)  
    vasighe = models.CharField(db_column='VASighe', max_length=250)
    mobile = models.CharField(db_column='Mobile', max_length=100, blank=True, null=True)
    fax = models.CharField(db_column='Fax', max_length=50, blank=True, null=True)
    phone = models.CharField(db_column='Phone', max_length=100, blank=True, null=True)
    address = models.CharField(db_column='Address', max_length=500, blank=True, null=True)
    poorsant = models.DecimalField(db_column='Poorsant', max_digits=6, decimal_places=2, blank=True, null=True)
    gsubdetailid = models.CharField(db_column='GSubDetailID', max_length=36, blank=True, null=True)
    gvisitorid = models.CharField(db_column='GVisitorID', primary_key=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    active = models.BooleanField(db_column='Active', blank=True, null=True)
    gpersonid = models.CharField(db_column='GPersonID', max_length=36)
    personcode = models.CharField(db_column='PersonCode', max_length=20, blank=True, null=True)
    personname = models.CharField(db_column='PersonName', max_length=101, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'View_AllVisitors'
        
        # This is an auto-generated Django model module.


class Visitortocustomer(models.Model):
    visitortocustomerid = models.IntegerField(db_column='VisitorToCustomerID')
    gvisitorid = models.CharField(db_column='GVisitorID', max_length=36, blank=True, null=True)
    gcustomerid = models.CharField(db_column='GCustomerID', unique=True, max_length=36, blank=True, null=True)
    gvisitortocustomerid = models.CharField(db_column='GVisitorToCustomerID', primary_key=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'VisitorToCustomer'


class Tbldetailgroup(models.Model):
    detailid = models.IntegerField(db_column='DetailID')
    detailname = models.CharField(db_column='DetailName', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    minsubdetailcode = models.CharField(db_column='MinSubDetailCode', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    maxsubdetailcode = models.CharField(db_column='MaxSubDetailCode', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    description = models.CharField(db_column='Description', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    grouptypecode = models.IntegerField(db_column='GroupTypeCode', blank=True, null=True)
    gdetailid = models.CharField(db_column='GDetailID', primary_key=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gcode = models.BigIntegerField(db_column='GCode', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tblDetailGroup'


class Tblsubdetailgroup(models.Model):
    detailid = models.IntegerField(db_column='DetailID', blank=True, null=True)
    subdetailid = models.IntegerField(db_column='SubDetailID')
    subdetailname = models.CharField(db_column='SubDetailName', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    description = models.CharField(db_column='Description', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    status = models.CharField(db_column='Status', max_length=1, db_collation='Arabic_CI_AS', blank=True, null=True)
    subdetailcode = models.CharField(db_column='SubDetailCode', unique=True, max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    costkindid = models.IntegerField(db_column='CostKindID', blank=True, null=True)
    gdetailid = models.ForeignKey('Tbldetailgroup', models.DO_NOTHING, db_column='GDetailID')
    gsubdetailid = models.CharField(db_column='GSubDetailID', max_length=36, primary_key=True)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gcostkindid = models.CharField(db_column='GCostKindID', max_length=36, blank=True, null=True)
    gcode = models.BigIntegerField(db_column='GCode', blank=True, null=True)
    lastticdate = models.DateTimeField(db_column='LastTicDate', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tblSubDetailGroup'


class Province(models.Model):
    provinceid = models.AutoField(db_column='ProvinceID', primary_key=True)
    provincename = models.CharField(db_column='ProvinceName', max_length=50, db_collation='Arabic_CI_AS')
    provincenamelatin = models.CharField(db_column='ProvinceNameLatin', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    gprovinceid = models.CharField(db_column='GProvinceID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    provincecode = models.IntegerField(db_column='ProvinceCode')

    class Meta:
        managed = False
        db_table = 'Province'


class Cities(models.Model):
    citiesid = models.AutoField(db_column='CitiesID', primary_key=True)
    citynamefarsi = models.CharField(db_column='CityNameFarsi', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    citynamelatin = models.CharField(db_column='CityNameLatin', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    citytelcode = models.CharField(db_column='CityTelCode', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    gcountryid = models.CharField(db_column='GCountryID', max_length=36, blank=True, null=True)
    gprovinceid = models.CharField(db_column='GProvinceID', max_length=36, blank=True, null=True)
    gcitiesid = models.CharField(db_column='GCitiesID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    citiescode = models.IntegerField(db_column='CitiesCode')

    class Meta:
        managed = False
        db_table = 'Cities'


class Areageography(models.Model):
    areageographyid = models.AutoField(db_column='AreaGeographyID', primary_key=True)
    areageographyparentid = models.IntegerField(db_column='AreaGeographyParentID', blank=True, null=True)
    code = models.CharField(db_column='Code', max_length=50, db_collation='Arabic_CI_AS')
    name = models.CharField(db_column='Name', max_length=50, db_collation='Arabic_CI_AS')
    gareageographyid = models.CharField(db_column='GAreaGeographyID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gareageographyparentid = models.CharField(db_column='GAreaGeographyParentID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'AreaGeography'


class Finalstatus(models.Model):
    code = models.SmallIntegerField(db_column='Code', primary_key=True)
    title = models.CharField(db_column='Title', max_length=50, db_collation='Arabic_CI_AS')
    gcode = models.CharField(db_column='GCode', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'FinalStatus'


class Salefactororderstock(models.Model):
    salefactororderstockid = models.CharField(db_column='SalefactorOrderStockId', primary_key=True, max_length=36)
    salefactorid = models.CharField(db_column='SalefactorId', max_length=36)
    orderstockid = models.CharField(db_column='OrderStockId', max_length=36)

    class Meta:
        managed = False
        db_table = 'SalefactorOrderStock'


class Tblorderstock(models.Model):
    orderstockid = models.AutoField(db_column='OrderStockID', primary_key=True)
    orderstockno = models.CharField(db_column='OrderStockNo', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    orderstockdate = models.CharField(db_column='OrderStockDate', max_length=10, db_collation='Arabic_CI_AS')
    tafzilid = models.IntegerField(db_column='TafzilID', blank=True, null=True)
    invid = models.IntegerField(db_column='InvID', blank=True, null=True)
    orderstockdesc = models.CharField(db_column='OrderStockDesc', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    regdate = models.CharField(db_column='RegDate', max_length=10, db_collation='Arabic_CI_AS')
    financialyear = models.IntegerField(db_column='FinancialYear')
    createdby = models.IntegerField(db_column='CreatedBy', blank=True, null=True)
    createddate = models.CharField(db_column='CreatedDate', max_length=10, db_collation='Arabic_CI_AS')
    lastupdatedby = models.IntegerField(db_column='LastUpdatedBy', blank=True, null=True)
    lastupdateddate = models.CharField(db_column='LastUpdatedDate', max_length=10, db_collation='Arabic_CI_AS')
    okby = models.IntegerField(db_column='OkBy', blank=True, null=True)
    okdate = models.CharField(db_column='OkDate', max_length=10, db_collation='Arabic_CI_AS')
    finalstatuscode = models.IntegerField(db_column='FinalStatusCode', blank=True, null=True)
    sanadid = models.IntegerField(db_column='SanadID', blank=True, null=True)
    orderkindcode = models.IntegerField(db_column='OrderKindCode', blank=True, null=True)
    gorderstockid = models.CharField(db_column='GOrderStockID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gtafzilid5 = models.CharField(db_column='GTafzilID5', max_length=36, blank=True, null=True)
    gtafzilid6 = models.CharField(db_column='GTafzilID6', max_length=36, blank=True, null=True)
    gtafzilid = models.CharField(db_column='GTafzilID', max_length=36, blank=True, null=True)
    ginvid = models.CharField(db_column='GInvID', max_length=36, blank=True, null=True)
    gsanadid = models.CharField(db_column='GSanadID', max_length=36, blank=True, null=True)
    gbillstockid = models.CharField(db_column='GBillStockId', max_length=36, blank=True, null=True)
    ginvaccid = models.CharField(db_column='GInvAccId', max_length=36, blank=True, null=True)
    ginvtafzil4id = models.CharField(db_column='GInvTafzil4ID', max_length=36, blank=True, null=True)
    ginvtafzil5id = models.CharField(db_column='GInvTafzil5ID', max_length=36, blank=True, null=True)
    ginvtafzil6id = models.CharField(db_column='GInvTafzil6ID', max_length=36, blank=True, null=True)
    gorderkindcode = models.CharField(db_column='GOrderKindCode', max_length=36, blank=True, null=True)
    gcreatedby = models.CharField(db_column='GCreatedBy', max_length=36, blank=True, null=True)
    glastupdatedby = models.CharField(db_column='GLastUpdatedBy', max_length=36, blank=True, null=True)
    gokby = models.CharField(db_column='GOkBy', max_length=36, blank=True, null=True)
    gfinalstatuscode = models.CharField(db_column='GFinalStatusCode', max_length=36, blank=True, null=True)
    orderstockdesc1 = models.CharField(db_column='OrderStockDesc1', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    orderstockdesc2 = models.CharField(db_column='OrderStockDesc2', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    orderstockdesc3 = models.CharField(db_column='OrderStockDesc3', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    orderstockdesc4 = models.CharField(db_column='OrderStockDesc4', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    orderstockdesc5 = models.CharField(db_column='OrderStockDesc5', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    greturnbuyaccid = models.CharField(db_column='GReturnBuyAccID', max_length=36, blank=True, null=True)
    sendsmscheck = models.BooleanField(db_column='SendSMSCheck', blank=True, null=True)
    atfno = models.CharField(db_column='AtfNo', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gordertransfersid = models.CharField(db_column='GOrderTransfersID', max_length=36, blank=True, null=True)
    gprefactorid = models.CharField(db_column='GPreFactorID', max_length=36, blank=True, null=True)
    gsalerequestid = models.CharField(db_column='GSaleRequestID', max_length=36, blank=True, null=True)
    orderstocktime = models.CharField(db_column='OrderStockTime', max_length=5, db_collation='Arabic_CI_AS', blank=True, null=True)
    sentstatuscode = models.IntegerField(db_column='SentStatusCode', blank=True, null=True)
    tahvildahande = models.CharField(db_column='TahvilDahande', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)
    tahvilgirande = models.CharField(db_column='TahvilGirande', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)
    gsalefactormasterid = models.CharField(db_column='GSaleFactorMasterId', max_length=36, blank=True, null=True)
    createbysalefactor = models.BooleanField(db_column='CreateBySaleFactor')
    islegal = models.BooleanField(db_column='IsLegal', blank=True, null=True)
    mashmolkindcode = models.IntegerField(db_column='MashmolKindCode', blank=True, null=True)
    centerprojectid1 = models.CharField(db_column='CenterProjectId1', max_length=36, blank=True, null=True)
    centerprojectid2 = models.CharField(db_column='CenterProjectId2', max_length=36, blank=True, null=True)
    masrafunitid = models.CharField(db_column='MasrafUnitId', max_length=36, blank=True, null=True)
    deletedby = models.CharField(db_column='DeletedBy', max_length=36, blank=True, null=True)
    deleteddate = models.CharField(db_column='DeletedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    isoffline = models.BooleanField(db_column='IsOffline')
    greasonby = models.CharField(db_column='GReasonBy', max_length=36, blank=True, null=True)
    reasondate = models.CharField(db_column='ReasonDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    reasontime = models.CharField(db_column='ReasonTime', max_length=5, db_collation='Arabic_CI_AS', blank=True, null=True)
    reasondesc = models.CharField(db_column='ReasonDesc', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tblOrderStock'
        unique_together = (('orderstockno', 'financialyear'),)


class Tblorderstockitems(models.Model):
    orderstockitemsid = models.AutoField(db_column='OrderStockItemsID', primary_key=True)
    quantityv1 = models.DecimalField(db_column='Quantityv1', max_digits=20, decimal_places=8, blank=True, null=True)
    unitprice = models.DecimalField(db_column='UnitPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    qualitycode = models.IntegerField(db_column='QualityCode', blank=True, null=True)
    radyabino = models.CharField(db_column='RadyabiNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    sefareshno = models.CharField(db_column='SefareshNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    gorderstockitemsid = models.CharField(db_column='GOrderStockItemsID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gorderstockid = models.CharField(db_column='GOrderStockID', max_length=36, blank=True, null=True)
    gkalaid = models.CharField(db_column='GKalaID', max_length=36, blank=True, null=True)
    gsubdetailid5 = models.CharField(db_column='GSubDetailID5', max_length=36, blank=True, null=True)
    gsubdetailid6 = models.CharField(db_column='GSubDetailID6', max_length=36, blank=True, null=True)
    gaccid = models.CharField(db_column='GAccID', max_length=36, blank=True, null=True)
    gkalasecunitid = models.CharField(db_column='GKalaSecUnitID', max_length=36, blank=True, null=True)
    secunitquantity = models.DecimalField(db_column='SecUnitQuantity', max_digits=20, decimal_places=8, blank=True, null=True)
    gsubdetailid = models.CharField(db_column='GSubDetailID', max_length=36, blank=True, null=True)
    isaward = models.BooleanField(db_column='IsAward')
    grequestkaladetailid = models.CharField(db_column='GRequestKalaDetailID', max_length=36, blank=True, null=True)
    requestkalaremain = models.DecimalField(db_column='RequestKalaRemain', max_digits=20, decimal_places=8, blank=True, null=True)
    vatprice = models.DecimalField(db_column='VATPrice', max_digits=18, decimal_places=0)
    gsalerequestmasterid = models.CharField(db_column='GSaleRequestMasterId', max_length=36, blank=True, null=True)
    ginvid = models.CharField(db_column='GInvId', max_length=36, blank=True, null=True)
    centerprojectid1 = models.CharField(db_column='CenterProjectId1', max_length=36, blank=True, null=True)
    centerprojectid2 = models.CharField(db_column='CenterProjectId2', max_length=36, blank=True, null=True)
    masrafunitid = models.CharField(db_column='MasrafUnitId', max_length=36, blank=True, null=True)
    kaladescript = models.CharField(db_column='KalaDescript', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    fromserial = models.CharField(db_column='FromSerial', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    toserial = models.CharField(db_column='ToSerial', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    saleuniqueid = models.CharField(db_column='SaleUniqueId', max_length=36, blank=True, null=True)
    requestuniqueid = models.CharField(db_column='RequestUniqueId', max_length=36, blank=True, null=True)
    uniqueid = models.CharField(db_column='UniqueId', max_length=36, blank=True, null=True)
    prefactoruniqueid = models.CharField(db_column='PreFactorUniqueId', max_length=36, blank=True, null=True)
    gattributedetailid = models.CharField(db_column='GAttributeDetailID', max_length=36, blank=True, null=True)
    rowid = models.IntegerField(db_column='RowId')
    discountprice = models.DecimalField(db_column='DiscountPrice', max_digits=18, decimal_places=0)
    discountpercent = models.DecimalField(db_column='DiscountPercent', max_digits=18, decimal_places=0)

    class Meta:
        managed = False
        db_table = 'tblOrderStockItems'


class Tblreceiptstock(models.Model):
    # ORM identity key; GReceiptStockID remains the unique document GUID.
    receiptstockid = models.AutoField(db_column='ReceiptStockID', primary_key=True)
    receiptstockno = models.CharField(db_column='ReceiptStockNo', max_length=10, db_collation='Arabic_CI_AS')
    receiptstockdate = models.CharField(db_column='ReceiptStockDate', max_length=10, db_collation='Arabic_CI_AS')
    receiptstockdesc = models.CharField(db_column='ReceiptStockDesc', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    regdate = models.CharField(db_column='RegDate', max_length=10, db_collation='Arabic_CI_AS')
    financialyear = models.IntegerField(db_column='FinancialYear')
    createddate = models.CharField(db_column='CreatedDate', max_length=10, db_collation='Arabic_CI_AS')
    lastupdateddate = models.CharField(db_column='LastUpdatedDate', max_length=10, db_collation='Arabic_CI_AS')
    okdate = models.CharField(db_column='OkDate', max_length=10, db_collation='Arabic_CI_AS')
    finalstatuscode = models.IntegerField(db_column='FinalStatusCode', blank=True, null=True)
    atfno = models.CharField(db_column='AtfNo', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    othercost = models.DecimalField(db_column='OtherCost', max_digits=18, decimal_places=0, blank=True, null=True)
    discount = models.DecimalField(db_column='Discount', max_digits=18, decimal_places=0, blank=True, null=True)
    recivekindcode = models.IntegerField(db_column='ReciveKindCode', blank=True, null=True)
    tax = models.DecimalField(db_column='Tax', max_digits=18, decimal_places=0, blank=True, null=True)
    greceiptstockid = models.CharField(db_column='GReceiptStockID', unique=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    ginvid = models.CharField(db_column='GInvID', max_length=36, blank=True, null=True)
    gcustid = models.CharField(db_column='GCustID', max_length=36, blank=True, null=True)
    gcreatedby = models.CharField(db_column='GCreatedBy', max_length=36, blank=True, null=True)
    glastupdatedby = models.CharField(db_column='GLastUpdatedBy', max_length=36, blank=True, null=True)
    gokby = models.CharField(db_column='GOkBy', max_length=36, blank=True, null=True)
    gfinalstatuscode = models.CharField(db_column='GFinalStatusCode', max_length=36, blank=True, null=True)
    gtransferid = models.CharField(db_column='GTransferId', max_length=36, blank=True, null=True)
    gmoinid = models.CharField(db_column='GMoinId', max_length=36, blank=True, null=True)
    gtafzil5id = models.CharField(db_column='GTafzil5Id', max_length=36, blank=True, null=True)
    gtafzil6id = models.CharField(db_column='GTafzil6Id', max_length=36, blank=True, null=True)
    gaccid = models.CharField(db_column='GAccId', max_length=36, blank=True, null=True)
    ginvtafzilid = models.CharField(db_column='GInvTafzilId', max_length=36, blank=True, null=True)
    ginvtafzilid5 = models.CharField(db_column='GInvTafzilId5', max_length=36, blank=True, null=True)
    ginvtafzilid6 = models.CharField(db_column='GInvTafzilId6', max_length=36, blank=True, null=True)
    gbillstockid = models.CharField(db_column='GBillStockID', max_length=36, blank=True, null=True)
    grecivekindcode = models.CharField(db_column='GReciveKindCode', max_length=36, blank=True, null=True)
    gsanadid = models.CharField(db_column='GSanadID', max_length=36, blank=True, null=True)
    receiptstockdesc1 = models.CharField(db_column='ReceiptStockDesc1', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    receiptstockdesc2 = models.CharField(db_column='ReceiptStockDesc2', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    receiptstockdesc3 = models.CharField(db_column='ReceiptStockDesc3', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    receiptstockdesc4 = models.CharField(db_column='ReceiptStockDesc4', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    receiptstockdesc5 = models.CharField(db_column='ReceiptStockDesc5', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    currencyrate = models.DecimalField(db_column='CurrencyRate', max_digits=19, decimal_places=4, blank=True, null=True)
    gcurrencytypeid = models.CharField(db_column='GCurrencyTypeID', max_length=36, blank=True, null=True)
    gorderstockid = models.CharField(db_column='GOrderStockID', max_length=36, blank=True, null=True)
    gpardakhtid = models.CharField(db_column='GPardakhtID', max_length=36, blank=True, null=True)
    islegal = models.BooleanField(db_column='IsLegal', blank=True, null=True)
    mashmolkindcode = models.IntegerField(db_column='MashmolKindCode', blank=True, null=True)
    receiptstocktime = models.CharField(db_column='ReceiptStockTime', max_length=5, db_collation='Arabic_CI_AS', blank=True, null=True)
    sentstatuscode = models.IntegerField(db_column='SentStatusCode', blank=True, null=True)
    tahvildahande = models.CharField(db_column='TahvilDahande', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)
    tahvilgirande = models.CharField(db_column='TahvilGirande', max_length=200, db_collation='Arabic_CI_AS', blank=True, null=True)
    pishpardakhtprice = models.DecimalField(db_column='PishPardakhtPrice', max_digits=18, decimal_places=0)
    gpishpardakhtaccid = models.CharField(db_column='GPishPardakhtAccId', max_length=36, blank=True, null=True)
    gpishpardakhttafzilid = models.CharField(db_column='GPishPardakhtTafzilId', max_length=36, blank=True, null=True)
    gpishpardakhttafzilid5 = models.CharField(db_column='GPishPardakhtTafzilId5', max_length=36, blank=True, null=True)
    gpishpardakhttafzilid6 = models.CharField(db_column='GPishPardakhtTafzilId6', max_length=36, blank=True, null=True)
    discountpercent = models.DecimalField(db_column='DiscountPercent', max_digits=18, decimal_places=2)
    gsalerequestid = models.CharField(db_column='GSaleRequestID', max_length=36, blank=True, null=True)
    centerprojectid1 = models.CharField(db_column='CenterProjectId1', max_length=36, blank=True, null=True)
    centerprojectid2 = models.CharField(db_column='CenterProjectId2', max_length=36, blank=True, null=True)
    masrafunitid = models.CharField(db_column='MasrafUnitId', max_length=36, blank=True, null=True)
    gbuyrequestid = models.CharField(db_column='GBuyRequestId', max_length=36, blank=True, null=True)
    gbranchid = models.CharField(db_column='GBranchId', max_length=36, blank=True, null=True)
    deletedby = models.CharField(db_column='DeletedBy', max_length=36, blank=True, null=True)
    deleteddate = models.CharField(db_column='DeletedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    isoffline = models.BooleanField(db_column='IsOffline')
    createbysaleretfactor = models.BooleanField(db_column='CreateBySaleRetFactor')
    taxid = models.CharField(db_column='TaxId', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    taxiddatetime = models.DateTimeField(db_column='TaxIdDateTime', blank=True, null=True)
    taxiduserid = models.CharField(db_column='TaxIdUserId', max_length=36, blank=True, null=True)
    sethandiothercost = models.BooleanField(db_column='SetHandiOtherCost')

    class Meta:
        managed = False
        db_table = 'tblReceiptStock'
        unique_together = (('receiptstockno', 'financialyear'),)


class Tblreceiptstockitem(models.Model):
    receiptstockitemid = models.AutoField(db_column='ReceiptStockItemID', primary_key=True)
    qualitycode = models.SmallIntegerField(db_column='QualityCode')
    quantityv1 = models.DecimalField(db_column='Quantityv1', max_digits=20, decimal_places=8, blank=True, null=True)
    unitprice = models.DecimalField(db_column='UnitPrice', max_digits=18, decimal_places=6, blank=True, null=True)
    othercost = models.DecimalField(db_column='OtherCost', max_digits=18, decimal_places=0, blank=True, null=True)
    radyabino = models.CharField(db_column='RadyabiNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    sefareshno = models.CharField(db_column='SefareshNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    greceiptstockitemid = models.CharField(db_column='GReceiptStockItemID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    greceiptstockid = models.CharField(db_column='GReceiptStockID', max_length=36, blank=True, null=True)
    gkalaid = models.CharField(db_column='GKalaID', max_length=36, blank=True, null=True)
    gkalasecunitid = models.CharField(db_column='GKalaSecUnitID', max_length=36, blank=True, null=True)
    secunitquantity = models.DecimalField(db_column='SecUnitQuantity', max_digits=20, decimal_places=8, blank=True, null=True)
    vatprice = models.DecimalField(db_column='VATPrice', max_digits=18, decimal_places=0)
    descript = models.CharField(db_column='Descript', max_length=150, db_collation='Arabic_CI_AS', blank=True, null=True)
    discountpercent = models.DecimalField(db_column='DiscountPercent', max_digits=18, decimal_places=2)
    discountprice = models.DecimalField(db_column='DiscountPrice', max_digits=18, decimal_places=0)
    gaccid = models.CharField(db_column='GAccID', max_length=36, blank=True, null=True)
    gsubdetailid = models.CharField(db_column='GSubDetailID', max_length=36, blank=True, null=True)
    gsubdetailid5 = models.CharField(db_column='GSubDetailID5', max_length=36, blank=True, null=True)
    gsubdetailid6 = models.CharField(db_column='GSubDetailID6', max_length=36, blank=True, null=True)
    isaward = models.BooleanField(db_column='IsAward')
    currencyprice = models.DecimalField(db_column='CurrencyPrice', max_digits=19, decimal_places=4)
    ginvid = models.CharField(db_column='GInvId', max_length=36)
    gkalaorderid = models.CharField(db_column='GKalaOrderID', max_length=36, blank=True, null=True)
    gfopaykalaid = models.CharField(db_column='GFOPayKalaID', max_length=36, blank=True, null=True)
    gfopaymahmolehid = models.CharField(db_column='GFOPayMahmolehID', max_length=36, blank=True, null=True)
    gmuorderid = models.CharField(db_column='GMuOrderID', max_length=36, blank=True, null=True)
    gmupaykalaid = models.CharField(db_column='GMuPayKalaID', max_length=36, blank=True, null=True)
    gmupaymahmooleid = models.CharField(db_column='GMuPayMahmooleID', max_length=36, blank=True, null=True)
    vatoption = models.IntegerField(db_column='VATOption')
    rowcostpercent = models.DecimalField(db_column='RowCostPercent', max_digits=6, decimal_places=2)
    rowcostprice = models.DecimalField(db_column='RowCostPrice', max_digits=18, decimal_places=0)
    gattachfileid = models.CharField(db_column='GAttachFileId', max_length=36, blank=True, null=True)
    gsalerequestid = models.CharField(db_column='GSaleRequestID', max_length=36, blank=True, null=True)
    centerprojectid1 = models.CharField(db_column='CenterProjectId1', max_length=36, blank=True, null=True)
    centerprojectid2 = models.CharField(db_column='CenterProjectId2', max_length=36, blank=True, null=True)
    masrafunitid = models.CharField(db_column='MasrafUnitId', max_length=36, blank=True, null=True)
    fromserial = models.CharField(db_column='FromSerial', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    toserial = models.CharField(db_column='ToSerial', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    buycontractid = models.CharField(db_column='BuyContractId', max_length=36, blank=True, null=True)
    gattributedetailid = models.CharField(db_column='GAttributeDetailID', max_length=36, blank=True, null=True)
    othercostvat = models.DecimalField(db_column='OtherCostVAT', max_digits=18, decimal_places=0)
    brokenamount = models.DecimalField(db_column='BrokenAmount', max_digits=20, decimal_places=8, blank=True, null=True)
    sumbroken = models.DecimalField(db_column='SumBroken', max_digits=20, decimal_places=8, blank=True, null=True)
    brokendate = models.CharField(db_column='BrokenDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    saleretreasonname = models.CharField(db_column='SaleRetReasonName', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tblReceiptStockItem'


class Sanadkala(models.Model):
    sanadkalaid = models.AutoField(db_column='SanadKalaID', primary_key=True)
    operdate = models.CharField(db_column='OperDate', max_length=10, db_collation='Arabic_CI_AS')
    unitprice = models.DecimalField(db_column='UnitPrice', max_digits=20, decimal_places=8, blank=True, null=True)
    operkind = models.IntegerField(db_column='OperKind', blank=True, null=True)
    varede = models.DecimalField(db_column='Varede', max_digits=20, decimal_places=8, blank=True, null=True)
    sadere = models.DecimalField(db_column='Sadere', max_digits=20, decimal_places=8, blank=True, null=True)
    othercost = models.DecimalField(db_column='OtherCost', max_digits=18, decimal_places=0)
    financialyear = models.IntegerField(db_column='FinancialYear')
    operno = models.CharField(db_column='OperNo', max_length=50, db_collation='Arabic_CI_AS', blank=True, null=True)
    radyabino = models.CharField(db_column='RadyabiNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    sefareshno = models.CharField(db_column='SefareshNo', max_length=20, db_collation='Arabic_CI_AS', blank=True, null=True)
    gsanadkalaid = models.CharField(db_column='GSanadKalaID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    ginvid = models.CharField(db_column='GInvID', max_length=36, blank=True, null=True)
    gkalaid = models.CharField(db_column='GKalaID', max_length=36, blank=True, null=True)
    goperid = models.CharField(db_column='GOperID', max_length=36, blank=True, null=True)
    goperkind = models.CharField(db_column='GOperKind', max_length=36, blank=True, null=True)
    gkalasecunitid = models.CharField(db_column='GKalaSecUnitID', max_length=36, blank=True, null=True)
    secunitsadere = models.DecimalField(db_column='SecUnitSadere', max_digits=20, decimal_places=8, blank=True, null=True)
    secunitvarede = models.DecimalField(db_column='SecUnitVarede', max_digits=20, decimal_places=8, blank=True, null=True)
    isaward = models.BooleanField(db_column='IsAward')
    descript = models.CharField(db_column='Descript', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    totalprice = models.DecimalField(db_column='TotalPrice', max_digits=25, decimal_places=0)
    directpaymentprice = models.DecimalField(db_column='DirectPaymentPrice', max_digits=25, decimal_places=0)
    overheadprice = models.DecimalField(db_column='OverHeadPrice', max_digits=25, decimal_places=0)
    sumkalaprice = models.DecimalField(db_column='SumKalaPrice', max_digits=25, decimal_places=0)
    sumotherprice = models.DecimalField(db_column='SumOtherPrice', max_digits=25, decimal_places=0)

    class Meta:
        managed = False
        db_table = 'SanadKala'


class Salefactorghest(models.Model):
    salefactorghestid = models.AutoField(db_column='SaleFactorGhestID', primary_key=True)
    ghestno = models.IntegerField(db_column='GhestNo')
    ghestprice = models.DecimalField(db_column='GhestPrice', max_digits=18, decimal_places=0)
    payprice = models.DecimalField(db_column='PayPrice', max_digits=18, decimal_places=0)
    gsalefactorghestid = models.CharField(db_column='GSaleFactorGhestID', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gsalefactormasterid = models.CharField(db_column='GSaleFactorMasterID', max_length=36, blank=True, null=True)
    gsalefactordetailid = models.CharField(db_column='GSaleFactorDetailID', max_length=36, blank=True, null=True)
    gdaryaftid = models.CharField(db_column='GDaryaftID', max_length=36, blank=True, null=True)
    usercreate = models.BooleanField(db_column='UserCreate')
    daryafttypecode = models.SmallIntegerField(db_column='DaryaftTypeCode')
    gaccid = models.CharField(db_column='GAccId', max_length=36, blank=True, null=True)
    gsubdetailid = models.CharField(db_column='GSubDetailId', max_length=36, blank=True, null=True)
    gsubdetailid5 = models.CharField(db_column='GSubDetailId5', max_length=36, blank=True, null=True)
    gsubdetailid6 = models.CharField(db_column='GSubDetailId6', max_length=36, blank=True, null=True)
    shghestdate = models.CharField(db_column='ShGhestDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    shpaydate = models.CharField(db_column='ShPayDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gprefactormasterid = models.CharField(db_column='GPreFactorMasterID', max_length=36, blank=True, null=True)
    gprefactordetailid = models.CharField(db_column='GPreFactorDetailID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'SaleFactorGhest'


class Tbldaryaft(models.Model):
    # Read-only unmanaged table: GDaryaftID is the ORM primary key.
    daryaftid = models.IntegerField(db_column='DaryaftID')
    regdate = models.CharField(db_column='RegDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    daryaftno = models.CharField(db_column='DaryaftNo', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    daryaftdate = models.CharField(db_column='DaryaftDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    totprice = models.DecimalField(db_column='TotPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    cashprice = models.DecimalField(db_column='CashPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    description = models.CharField(db_column='Description', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    fishprice = models.DecimalField(db_column='FishPrice', max_digits=18, decimal_places=0, blank=True, null=True)
    fishno = models.CharField(db_column='FishNo', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    daryaftkind = models.CharField(db_column='DaryaftKind', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    financialyear = models.IntegerField(db_column='FinancialYear', blank=True, null=True)
    currencypricenaghd = models.DecimalField(db_column='CurrencyPriceNaghd', max_digits=18, decimal_places=8, blank=True, null=True)
    currencyratenaghd = models.DecimalField(db_column='CurrencyRateNaghd', max_digits=19, decimal_places=4, blank=True, null=True)
    currencypricebank = models.DecimalField(db_column='CurrencyPriceBank', max_digits=18, decimal_places=8, blank=True, null=True)
    currencyratebank = models.DecimalField(db_column='CurrencyRateBank', max_digits=19, decimal_places=4, blank=True, null=True)
    atfno = models.CharField(db_column='AtfNo', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    gdaryaftid = models.CharField(db_column='GDaryaftID', primary_key=True, max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)
    gcashid = models.CharField(db_column='GCashID', max_length=36, blank=True, null=True)
    gbankid = models.CharField(db_column='GBankID', max_length=36, blank=True, null=True)
    gcurrencytypeidnaghd = models.CharField(db_column='GCurrencyTypeIDNaghd', max_length=36, blank=True, null=True)
    gcurrencytypeidbank = models.CharField(db_column='GCurrencyTypeIDBank', max_length=36, blank=True, null=True)
    gsanadid = models.CharField(db_column='GSanadID', max_length=36, blank=True, null=True)
    othergaccid = models.CharField(db_column='OtherGAccID', max_length=36, blank=True, null=True)
    othergtafzilid = models.CharField(db_column='OtherGTafzilID', max_length=36, blank=True, null=True)
    othergtafzilid5 = models.CharField(db_column='OtherGTafzilID5', max_length=36, blank=True, null=True)
    othergtafzilid6 = models.CharField(db_column='OtherGTafzilID6', max_length=36, blank=True, null=True)
    sentstatuscode = models.IntegerField(db_column='SentStatusCode', blank=True, null=True)
    gcurrencytypeidother = models.CharField(db_column='GCurrencyTypeIDOther', max_length=36, blank=True, null=True)
    currencyrateother = models.DecimalField(db_column='CurrencyRateOther', max_digits=19, decimal_places=4, blank=True, null=True)
    gprefactormasterid = models.CharField(db_column='GPreFactorMasterId', max_length=36, blank=True, null=True)
    createdby = models.CharField(db_column='CreatedBy', max_length=36, blank=True, null=True)
    createddate = models.CharField(db_column='CreatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    lastupdatedby = models.CharField(db_column='LastUpdatedBy', max_length=36, blank=True, null=True)
    lastupdateddate = models.CharField(db_column='LastUpdatedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    deletedby = models.CharField(db_column='DeletedBy', max_length=36, blank=True, null=True)
    deleteddate = models.CharField(db_column='DeletedDate', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)
    canchangeprice = models.BooleanField(db_column='CanChangePrice')
    isoffline = models.BooleanField(db_column='IsOffline')

    class Meta:
        managed = False
        db_table = 'tblDaryaft'
        unique_together = (('daryaftno', 'financialyear'),)


class Daryaftkind(models.Model):
    daryaftkindcode = models.SmallIntegerField(db_column='DaryaftKindCode', primary_key=True)
    daryaftkindname = models.CharField(db_column='DaryaftKindName', max_length=50, db_collation='Arabic_CI_AS')
    gdaryaftkindcode = models.CharField(db_column='GDaryaftKindCode', max_length=36)
    gcompanyid = models.CharField(db_column='GCompanyID', max_length=36, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'DaryaftKind'


class Visitreports(models.Model):
    # SQL Server identity is read-only; GVisitID is the ORM primary key.
    visitid = models.BigIntegerField(db_column='VisitID', blank=True, null=True, editable=False)
    gvisitid = models.CharField(db_column='GVisitID', primary_key=True, max_length=36)
    gcustomerid = models.CharField(db_column='GCustomerId', max_length=36)
    gvisitorid = models.CharField(db_column='GVisitorID', max_length=36)
    visitdate = models.CharField(db_column='VisitDate', max_length=10, db_collation='Arabic_CI_AS')
    audiopath = models.CharField(db_column='AudioPath', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    audiocontenttype = models.CharField(db_column='AudioContentType', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    transcript = models.TextField(db_column='Transcript', db_collation='Arabic_CI_AS', blank=True, null=True)
    summary = models.CharField(db_column='Summary', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    processingstatus = models.CharField(db_column='ProcessingStatus', max_length=30, db_collation='Arabic_CI_AS')
    createdat = models.CharField(db_column='CreatedAt', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)

    visittime = models.CharField(db_column='VisitTime', max_length=10, db_collation='Arabic_CI_AS')

    class Meta:
        managed = False
        db_table = 'VisitReports'


class Visitplans(models.Model):
    # Database-generated SQL Server identity; omitted from inserts.
    planid = models.BigIntegerField(db_column='PlanID', blank=True, null=True, editable=False)
    gplanid = models.CharField(db_column='GPlanID', primary_key=True, max_length=36)
    gcustomerid = models.CharField(db_column='GCustomerId', max_length=36)
    gvisitorid = models.CharField(db_column='GVisitorID', max_length=36)
    gcreatorid = models.CharField(db_column='GCreatorID', max_length=36)
    plandate = models.CharField(db_column='PlanDate', max_length=10, db_collation='Arabic_CI_AS')
    status = models.CharField(db_column='Status', max_length=30, db_collation='Arabic_CI_AS')
    createdat = models.CharField(db_column='CreatedAt', max_length=10, db_collation='Arabic_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'VisitPlans'


class Visitmessages(models.Model):
    messageid = models.IntegerField(db_column='MessageID', editable=False)
    messagetype = models.CharField(db_column='MessageType', max_length=30, db_collation='Arabic_CI_AS')
    messagetext = models.CharField(db_column='MessageText', max_length=1000, db_collation='Arabic_CI_AS', blank=True, null=True)
    audiopath = models.CharField(db_column='AudioPath', max_length=500, db_collation='Arabic_CI_AS', blank=True, null=True)
    audiocontenttype = models.CharField(db_column='AudioContentType', max_length=100, db_collation='Arabic_CI_AS', blank=True, null=True)
    messagetime = models.CharField(db_column='MessageTime', max_length=20, db_collation='Arabic_CI_AS')
    createdat = models.CharField(db_column='CreatedAt', max_length=12, db_collation='Arabic_CI_AS')
    gmessageid = models.CharField(db_column='GMessageID', primary_key=True, max_length=36)
    gsenderid = models.CharField(db_column='GSenderID', max_length=36)
    gcustomerid = models.CharField(db_column='GCustomerID', max_length=36)

    class Meta:
        managed = False
        db_table = 'VisitMessages'


class Visitnotes(models.Model):
    noteid = models.BigIntegerField(db_column='NoteID', editable=False)
    note = models.CharField(db_column='Note', max_length=500, db_collation='Arabic_CI_AS')
    notetime = models.CharField(db_column='NoteTime', max_length=20, db_collation='Arabic_CI_AS')
    notedate = models.CharField(db_column='NoteDate', max_length=12, db_collation='Arabic_CI_AS')
    gnoteid = models.CharField(db_column='GNoteID', primary_key=True, max_length=36)
    gcreatorid = models.CharField(db_column='GCreatorID', max_length=36)
    gvisitorid = models.CharField(db_column='GVisitorID', max_length=36)

    class Meta:
        managed = False
        db_table = 'VisitNotes'
