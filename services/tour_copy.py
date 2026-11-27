"""Static tour copy and navigation. The underlying application remains English."""
PAGES = {'dashboard':'Dashboard','period':'Dashboard','transactions':'Transactions','import':'Transactions','receivables':'Receivables','questions':'Finance questions','voice':'Voice transaction','history':'Audit log','settings':'Dashboard'}
COPY = {
'English': {
 'welcome':('Welcome to FinCopilot','Take a quick tour to see where to record transactions, check your money and ask questions.'),
 'resume':('Continue your tour','Your tour was interrupted. Resume where you left off or skip for now.'),
 'actions':('Start tour','Skip for now','Resume','Back','Next','Skip tour','Done','Take a tour','Step','of','Close tour'),
 'steps':[
 ('See your dashboard','Review recorded sales, spending and customer balances on this page.'),
 ('Choose a reporting month','Use Select month to change the period shown on the dashboard.'),
 ('Record a transaction','Use Add a transaction to enter a sale, purchase, expense or payment.'),
 ('Import your records','Use Import CSV to upload a transaction file. Check it before choosing Import transactions.'),
 ('Review customer balances','Open Receivables to review recorded unpaid amounts and receipts.'),
 ('Ask about your money','Type a question or record one in English. Open the database result beneath an answer to inspect its data.'),
 ('Review a voice transaction','Record or type a transaction command, then review its details and explicitly confirm before saving.'),
 ('Review activity','The Audit log shows recorded actions for your shop.'),
 ('Shop settings and help','Open Shop settings in the sidebar to change your language preference. Use Help to replay this tour.') ]},
'Hindi': {
 'welcome':('FinCopilot में आपका स्वागत है','लेनदेन दर्ज करने, अपना पैसा देखने और सवाल पूछने की जगहों का छोटा सा परिचय लें।'),
 'resume':('अपना परिचय जारी रखें','पिछला परिचय अधूरा है। वहीं से शुरू करें या अभी छोड़ दें।'),
 'actions':('परिचय शुरू करें','अभी छोड़ें','जारी रखें','पीछे','आगे','परिचय छोड़ें','पूरा','परिचय देखें','चरण','में से','परिचय बंद करें'),
 'steps':[
 ('डैशबोर्ड देखें','यहाँ दर्ज बिक्री, खर्च और ग्राहकों की बकाया राशि देखें।'),
 ('रिपोर्ट का महीना चुनें','डैशबोर्ड की अवधि बदलने के लिए Select month का उपयोग करें।'),
 ('लेनदेन दर्ज करें','Add a transaction में बिक्री, खरीद, खर्च या भुगतान दर्ज करें।'),
 ('रिकॉर्ड आयात करें','Import CSV से लेनदेन फ़ाइल चुनें। Import transactions दबाने से पहले फ़ाइल जाँचें।'),
 ('ग्राहक बकाया देखें','दर्ज बकाया और प्राप्त भुगतान देखने के लिए Receivables खोलें।'),
 ('पैसे के बारे में पूछें','सवाल लिखें या अंग्रेज़ी में रिकॉर्ड करें। उत्तर के नीचे database result में आँकड़े देखें।'),
 ('आवाज़ से लेनदेन जाँचें','लेनदेन बोलें या लिखें, फिर सहेजने से पहले विवरण जाँचकर पुष्टि करें।'),
 ('गतिविधि देखें','Audit log में अपनी दुकान की दर्ज गतिविधियाँ देखें।'),
 ('दुकान की सेटिंग और सहायता','भाषा बदलने के लिए साइडबार में Shop settings खोलें। Help से यह परिचय फिर देखें।')]},
'Kannada': {
 'welcome':('FinCopilot ಗೆ ಸ್ವಾಗತ','ವಹಿವಾಟು ದಾಖಲಿಸುವ, ಹಣ ಪರಿಶೀಲಿಸುವ ಮತ್ತು ಪ್ರಶ್ನೆ ಕೇಳುವ ಸ್ಥಳಗಳನ್ನು ನೋಡಲು ಸಣ್ಣ ಪರಿಚಯ ಪಡೆಯಿರಿ.'),
 'resume':('ಪರಿಚಯವನ್ನು ಮುಂದುವರಿಸಿ','ನಿಮ್ಮ ಪರಿಚಯ ಅಪೂರ್ಣವಾಗಿದೆ. ಅಲ್ಲಿಂದ ಮುಂದುವರಿಸಿ ಅಥವಾ ಸದ್ಯಕ್ಕೆ ಬಿಡಿ.'),
 'actions':('ಪರಿಚಯ ಆರಂಭಿಸಿ','ಸದ್ಯಕ್ಕೆ ಬಿಡಿ','ಮುಂದುವರಿಸಿ','ಹಿಂದೆ','ಮುಂದೆ','ಪರಿಚಯ ಬಿಡಿ','ಮುಗಿಸಿ','ಪರಿಚಯ ನೋಡಿ','ಹಂತ','ರಲ್ಲಿ','ಪರಿಚಯ ಮುಚ್ಚಿ'),
 'steps':[
 ('ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ನೋಡಿ','ಇಲ್ಲಿ ದಾಖಲಾದ ಮಾರಾಟ, ವೆಚ್ಚ ಮತ್ತು ಗ್ರಾಹಕರ ಬಾಕಿ ನೋಡಿ.'),
 ('ವರದಿ ತಿಂಗಳು ಆಯ್ಕೆ ಮಾಡಿ','ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ಅವಧಿ ಬದಲಿಸಲು Select month ಬಳಸಿ.'),
 ('ವಹಿವಾಟು ದಾಖಲಿಸಿ','Add a transaction ನಲ್ಲಿ ಮಾರಾಟ, ಖರೀದಿ, ವೆಚ್ಚ ಅಥವಾ ಪಾವತಿ ದಾಖಲಿಸಿ.'),
 ('ದಾಖಲೆಗಳನ್ನು ಆಮದು ಮಾಡಿ','Import CSV ಮೂಲಕ ವಹಿವಾಟಿನ ಕಡತ ಆಯ್ಕೆ ಮಾಡಿ. Import transactions ಒತ್ತುವ ಮೊದಲು ಕಡತ ಪರಿಶೀಲಿಸಿ.'),
 ('ಗ್ರಾಹಕರ ಬಾಕಿ ನೋಡಿ','ದಾಖಲಾದ ಬಾಕಿ ಮತ್ತು ಸ್ವೀಕೃತ ಪಾವತಿಗಳನ್ನು ನೋಡಲು Receivables ತೆರೆಯಿರಿ.'),
 ('ಹಣದ ಬಗ್ಗೆ ಕೇಳಿ','ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಧ್ವನಿ ದಾಖಲಿಸಿ. ಉತ್ತರದ ಕೆಳಗಿನ database result ನಲ್ಲಿ ಮಾಹಿತಿ ನೋಡಿ.'),
 ('ಧ್ವನಿ ವಹಿವಾಟು ಪರಿಶೀಲಿಸಿ','ವಹಿವಾಟನ್ನು ಹೇಳಿ ಅಥವಾ ಟೈಪ್ ಮಾಡಿ; ಉಳಿಸುವ ಮೊದಲು ವಿವರ ಪರಿಶೀಲಿಸಿ ಖಚಿತಪಡಿಸಿ.'),
 ('ಚಟುವಟಿಕೆ ಪರಿಶೀಲಿಸಿ','Audit log ನಲ್ಲಿ ನಿಮ್ಮ ಅಂಗಡಿಯ ದಾಖಲಾದ ಚಟುವಟಿಕೆಗಳನ್ನು ನೋಡಿ.'),
 ('ಅಂಗಡಿ ಸೆಟ್ಟಿಂಗ್ ಮತ್ತು ಸಹಾಯ','ಭಾಷೆ ಬದಲಿಸಲು ಬದಿಯ ಪಟ್ಟಿಯ Shop settings ತೆರೆಯಿರಿ. Help ಮೂಲಕ ಪರಿಚಯವನ್ನು ಮತ್ತೆ ನೋಡಿ.')]}}
