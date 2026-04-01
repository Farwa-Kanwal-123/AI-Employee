/**
 * Email MCP Server for FTE Silver Tier
 * Simple HTTP server for sending emails via Gmail API
 */

const express = require('express');
const { google } = require('googleapis');
const { authenticate } = require('@google-cloud/local-auth');
const fs = require('fs');
const path = require('path');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(express.json());

// Paths
const CREDENTIALS_PATH = path.join(__dirname, '../../credentials.json');
const TOKEN_PATH = path.join(__dirname, '../../token.json');

/**
 * Load or refresh OAuth2 credentials
 */
async function getGmailService() {
    const credentials = JSON.parse(fs.readFileSync(CREDENTIALS_PATH, 'utf-8'));
    
    const oauth2Client = new google.auth.OAuth2(
        credentials.installed.client_id,
        credentials.installed.client_secret,
        credentials.installed.redirect_uris[0]
    );
    
    // Load saved token if exists
    if (fs.existsSync(TOKEN_PATH)) {
        const token = JSON.parse(fs.readFileSync(TOKEN_PATH, 'utf-8'));
        oauth2Client.setCredentials(token);
    } else {
        // Interactive auth - opens browser
        console.log('No token found. Starting OAuth flow...');
        const auth = await authenticate({
            keyfilePath: CREDENTIALS_PATH,
            scopes: ['https://www.googleapis.com/auth/gmail.send']
        });
        oauth2Client.setCredentials(auth.credentials);
        
        // Save token for future use
        fs.writeFileSync(TOKEN_PATH, JSON.stringify(auth.credentials));
        console.log('Token saved to', TOKEN_PATH);
    }
    
    return google.gmail({ version: 'v1', auth: oauth2Client });
}

/**
 * Create email message with MIME format
 */
function createEmail(to, subject, body, cc = '', isHtml = false) {
    const contentType = isHtml ? 'text/html; charset=utf-8' : 'text/plain; charset=utf-8';
    
    let headers = [
        `To: ${to}`,
        `From: me`,
        cc ? `Cc: ${cc}` : '',
        `Subject: ${subject}`,
        `MIME-Version: 1.0`,
        `Content-Type: ${contentType}`,
        `Content-Transfer-Encoding: base64`
    ].filter(h => h).join('\r\n');
    
    const message = `${headers}\r\n\r\n${body}`;
    const encoded = Buffer.from(message)
        .toString('base64')
        .replace(/\+/g, '-')
        .replace(/\//g, '_')
        .replace(/=+$/, '');
    
    return { raw: encoded };
}

/**
 * Send email endpoint
 */
app.post('/send', async (req, res) => {
    try {
        const { to, subject, body, cc = '', is_html = false } = req.body;
        
        // Validate required fields
        if (!to || !subject || !body) {
            return res.status(400).json({
                success: false,
                error: 'Missing required fields: to, subject, body'
            });
        }
        
        // Validate email format (simple check)
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        const recipients = [to, ...(cc ? cc.split(',') : [])];
        for (const email of recipients) {
            if (!emailRegex.test(email.trim())) {
                return res.status(400).json({
                    success: false,
                    error: `Invalid email address: ${email}`
                });
            }
        }
        
        console.log(`Sending email to: ${to}, subject: ${subject}`);
        
        // Get Gmail service
        const gmail = await getGmailService();
        
        // Create and send email
        const email = createEmail(to, subject, body, cc, is_html);
        
        const response = await gmail.users.messages.send({
            userId: 'me',
            requestBody: email
        });
        
        console.log(`Email sent successfully! Message ID: ${response.data.id}`);
        
        res.json({
            success: true,
            message: 'Email sent successfully',
            messageId: response.data.id,
            threadId: response.data.threadId
        });
        
    } catch (error) {
        console.error('Error sending email:', error.message);
        
        // Handle OAuth errors
        if (error.message.includes('invalid_grant')) {
            // Token expired, delete it to force re-auth
            if (fs.existsSync(TOKEN_PATH)) {
                fs.unlinkSync(TOKEN_PATH);
                console.log('Expired token deleted');
            }
        }
        
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * Health check endpoint
 */
app.get('/health', (req, res) => {
    res.json({
        status: 'ok',
        service: 'email-mcp',
        timestamp: new Date().toISOString()
    });
});

/**
 * Queue processor - watches email_queue folder
 */
const QUEUE_DIR = path.join(__dirname, '../../Logs/email_queue');
const PROCESSED_DIR = path.join(__dirname, '../../Logs/email_queue/processed');

async function processQueue() {
    try {
        if (!fs.existsSync(QUEUE_DIR)) {
            return;
        }
        
        const files = fs.readdirSync(QUEUE_DIR)
            .filter(f => f.endsWith('.json'));
        
        if (files.length === 0) {
            return;
        }
        
        // Ensure processed directory exists
        if (!fs.existsSync(PROCESSED_DIR)) {
            fs.mkdirSync(PROCESSED_DIR, { recursive: true });
        }
        
        for (const file of files) {
            try {
                const filePath = path.join(QUEUE_DIR, file);
                const content = fs.readFileSync(filePath, 'utf-8');
                const emailData = JSON.parse(content);
                
                console.log(`Processing queue file: ${file}`);
                
                // Send email
                const gmail = await getGmailService();
                const email = createEmail(
                    emailData.to,
                    emailData.subject,
                    emailData.body,
                    emailData.cc || '',
                    emailData.is_html || false
                );
                
                const response = await gmail.users.messages.send({
                    userId: 'me',
                    requestBody: email
                });
                
                console.log(`✓ Email sent from queue: ${file} -> ${response.data.id}`);
                
                // Move to processed
                fs.renameSync(filePath, path.join(PROCESSED_DIR, file));
                
            } catch (error) {
                console.error(`✗ Failed to process ${file}: ${error.message}`);
            }
        }
    } catch (error) {
        console.error('Queue processing error:', error.message);
    }
}

// Start server
app.listen(PORT, () => {
    console.log('='.repeat(50));
    console.log('Email MCP Server Started');
    console.log('='.repeat(50));
    console.log(`Port: ${PORT}`);
    console.log(`Queue directory: ${QUEUE_DIR}`);
    console.log('\nEndpoints:');
    console.log('  POST /send     - Send email (JSON: to, subject, body, cc, is_html)');
    console.log('  GET  /health   - Health check');
    console.log('\nQueue processor running (checks every 5 seconds)');
    console.log('Press Ctrl+C to stop\n');
    
    // Process queue every 5 seconds
    setInterval(processQueue, 5000);
    
    // Initial queue check
    setTimeout(processQueue, 2000);
});

// Graceful shutdown
process.on('SIGINT', () => {
    console.log('\nShutting down Email MCP Server...');
    process.exit(0);
});
